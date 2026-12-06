"""Compare retrieval on a separately authored, synthetic diagnostic set.

Labels are agent-authored, not independently human verified. This is not an
answer-quality, entailment or production-reliability benchmark.
"""
import json
from pathlib import Path
import tempfile
from core.runtime import ROOT, PolicyAssistant, load_hr_policies
from core.storage import Store


def run():
    cases = json.loads((ROOT / 'domains/hr/retrieval_review_v2.json').read_text(encoding='utf-8'))
    rows = []
    with tempfile.TemporaryDirectory(prefix='entai-independent-probes-') as tmp:
        with Store(Path(tmp) / 'hr.db') as store:
            store.index_policies(load_hr_policies())
            for expanded in (False, True):
                assistant = PolicyAssistant(store, expand_synonyms=expanded)
                tp = fp = fn = 0
                details = []
                for case in cases:
                    actual = {p['id'] for p in assistant.ask(case['question'])['evidence']}
                    expected = set(case['relevant'])
                    tp += len(actual & expected)
                    fp += len(actual - expected)
                    fn += len(expected - actual)
                    details.append({'id': case['id'], 'retrieved': sorted(actual),
                                    'missing': sorted(expected - actual), 'extra': sorted(actual - expected)})
                rows.append({'variant': 'revised' if expanded else 'baseline',
                             'micro_precision': round(tp / (tp + fp), 3) if tp + fp else None,
                             'micro_recall': round(tp / (tp + fn), 3) if tp + fn else None,
                             'cases': details})
    return {'comparisons': rows, 'limitations': 'Small agent-authored synthetic set; labels require human review. '
            'Evidence relevance is not claim support, abstention correctness, or answer quality.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
