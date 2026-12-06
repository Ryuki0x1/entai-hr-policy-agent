"""Bounded answer regressions, with opt-in live calls and separate fixture paths."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
from time import perf_counter

from core.config import configured_model, settings
from core.models import ModelError
from core.runtime import ROOT, load_hr_policies
from core.service import AnswerService
from core.storage import Store


def grade(case, output, evidence_ids=None):
    """Run deterministic checks; a pass is not semantic evidence verification.

    Expected citations are an exact set when explicitly listed. For an
    insufficient-evidence case without expected citations, related retrieved
    evidence may be cited, but invented source IDs must never pass. If no
    evidence was supplied, the only acceptable citation list is empty.
    """
    if not isinstance(output, dict):
        output = {}
    answer = output.get('answer', '')
    valid_answer = isinstance(answer, str) and bool(answer.strip())
    answer = answer.casefold() if isinstance(answer, str) else ''
    citations = output.get('citations')
    valid_citations = (isinstance(citations, list)
                       and all(isinstance(c, str) and bool(c.strip()) for c in citations)
                       and len(citations) == len(set(citations)))
    cited = set(citations) if valid_citations else set()
    expected = set(case['expected_citations'])
    # Standalone grading without an evidence list is deliberately conservative.
    allowed = set(evidence_ids) if evidence_ids is not None else expected
    citation_match = (cited == expected if expected else
                      cited.issubset(allowed) if case['expected_status'] == 'insufficient_evidence'
                      else not cited)
    checks = {
        'status': output.get('status') == case['expected_status'],
        'answer_format': valid_answer,
        'citation_format': valid_citations,
        'citation_evidence': valid_citations and cited.issubset(allowed),
        'expected_citations': valid_citations and citation_match,
        'required_terms': all(term.casefold() in answer for term in case['required_terms']),
        'forbidden_terms': all(term.casefold() not in answer for term in case['forbidden_terms']),
    }
    return {'passed': all(checks.values()), 'checks': checks}


class InvalidEvaluationResponse(Exception):
    """An adapter returned a malformed answer that cannot be scored."""


class BudgetModel:
    def __init__(self, model, limit):
        self.inner, self.limit, self.calls = model, limit, 0
        self.model = model.model

    def answer(self, question, evidence):
        if self.calls >= self.limit:
            raise ModelError('Evaluation budget exhausted.', code='budget')
        self.calls += 1
        output = self.inner.answer(question, evidence)
        # Apply to every adapter, including fakes: a malformed result should be
        # a failed evaluation case rather than crash service/result handling.
        if (not isinstance(output, dict)
                or output.get('status') not in ('answered', 'insufficient_evidence')
                or not isinstance(output.get('answer'), str) or not output['answer'].strip()
                or not isinstance(output.get('citations'), list)
                or any(not isinstance(c, str) or not c.strip() for c in output['citations'])):
            raise InvalidEvaluationResponse
        return output


def evaluate(model, cases, limit=8):
    if type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError('Call limit must be between 1 and 10.')
    bounded = BudgetModel(model, limit)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for case in cases:
            if bounded.calls >= limit:
                rows.append({'id': case['id'], 'outcome': 'not_run_budget'})
                continue
            policies = (load_hr_policies() if case['fixture'] == 'standard' else
                        json.loads((ROOT / 'domains/hr/eval_conflicts.json').read_text(encoding='utf-8')))
            with Store(Path(tmp) / 'eval.db') as store:
                store.index_policies(policies)
            service = AnswerService(Path(tmp) / 'eval.db', bounded)
            started = perf_counter()
            before = bounded.calls
            try:
                if case['path'] == 'service':
                    output = service.ask(case['question'], 'model')
                    if output['status'] == 'model_unavailable':
                        rows.append({'id': case['id'], 'outcome': 'provider_error',
                                     'error_code': output.get('error_code', 'provider_or_validation')})
                        break
                else:
                    output = bounded.answer(case['question'], policies)
                evidence = output.get('evidence', []) if case['path'] == 'service' else policies
                result = grade(case, output, evidence_ids={item['id'] for item in evidence})
                rows.append({'id': case['id'], 'category': case['category'], 'path': case['path'],
                             'outcome': 'passed' if result['passed'] else 'failed',
                             'checks': result['checks'],
                             'provider_called': bounded.calls > before,
                             'latency_ms': round((perf_counter() - started) * 1000, 2),
                             'response': {k: output[k] for k in ('status', 'answer', 'citations')}})
            except InvalidEvaluationResponse:
                rows.append({'id': case['id'], 'category': case['category'], 'path': case['path'],
                             'outcome': 'failed', 'checks': {'response_format': False},
                             'provider_called': bounded.calls > before,
                             'latency_ms': round((perf_counter() - started) * 1000, 2),
                             'response': None})
            except ModelError as exc:
                rows.append({'id': case['id'], 'outcome': 'provider_error',
                             'error_code': getattr(exc, 'code', 'unknown'),
                             'http_status': getattr(exc, 'http_status', None)})
                break  # No automatic retries, fallbacks, or remaining calls after an error.
    return {'run_at_utc': datetime.now(timezone.utc).isoformat(), 'model': bounded.model,
            'provider_attempts': bounded.calls, 'call_limit': limit, 'total_cases': len(cases),
            'passed': sum(r['outcome'] == 'passed' for r in rows),
            'failed': sum(r['outcome'] == 'failed' for r in rows),
            'not_run': len(cases) - sum(r['outcome'] in ('passed', 'failed', 'provider_error') for r in rows),
            'cases': rows,
            'limitations': 'Passed means automated status, citation set and literal text checks only. Citation membership does not prove claim support. These checks can miss negation, invented details, incomplete answers or wrongly resolved conflicts; inspect answers against sources separately. Synthetic data only.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', help='Allow bounded calls using the confirmed Free-tier key')
    parser.add_argument('--max-calls', type=int, default=8)
    parser.add_argument('--case', help='Run one case ID')
    parser.add_argument('--category', help='Run cases in one category')
    parser.add_argument('--output', default='artifacts/answer-eval.json')
    args = parser.parse_args()
    if not args.live:
        parser.error('Live calls require --live; use unittest for offline regressions.')
    cases = json.loads((ROOT / 'domains/hr/answer_eval_cases.json').read_text(encoding='utf-8'))
    if args.case:
        cases = [case for case in cases if case['id'] == args.case]
    if args.category:
        cases = [case for case in cases if case['category'] == args.category]
    if not cases:
        parser.error('No matching cases.')
    model = configured_model(settings())
    if model is None:
        parser.error('Set a key and confirm the Free tier in .env before live calls.')
    report = evaluate(model, cases, args.max_calls)
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report['passed'] == len(cases) else 1


if __name__ == '__main__':
    raise SystemExit(main())
