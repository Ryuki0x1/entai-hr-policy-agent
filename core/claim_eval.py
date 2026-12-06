"""Audit labelled synthetic claim fixtures; this is not semantic entailment.

The labels are manually curated examples, not independent human verification.
The runner checks source-span integrity and citation mapping, not whether a
claim actually follows from the quoted passage.
"""
import json
from pathlib import Path

from core.runtime import ROOT, load_hr_policies


CASES = ROOT / 'domains/hr/claim_eval_cases.json'
CONFLICTS = ROOT / 'domains/hr/eval_conflicts.json'
LABELS = {'supported', 'contradicted', 'partially_supported',
          'supported_uncertainty', 'supported_in_uncited_source', 'unsupported'}


def run(cases_path=CASES):
    cases = json.loads(Path(cases_path).read_text(encoding='utf-8'))
    if not isinstance(cases, list) or not cases:
        raise ValueError('Claim cases must be a nonempty list.')
    fixtures = {'standard': load_hr_policies(),
                'conflict': json.loads(CONFLICTS.read_text(encoding='utf-8'))}
    indexes = {key: {item['id']: item for item in policies} for key, policies in fixtures.items()}
    results = []
    seen = set()
    fields = {'id', 'fixture', 'question', 'claim', 'support_label', 'citations', 'evidence',
              'expected_citations_valid', 'expected_quote_integrity', 'review_note'}
    for case in cases:
        if (not isinstance(case, dict) or set(case) != fields
                or any(not isinstance(case[k], str) or not case[k].strip()
                       for k in ('id', 'fixture', 'question', 'claim', 'support_label', 'review_note'))
                or case['id'] in seen or case['fixture'] not in indexes or case['support_label'] not in LABELS
                or type(case['expected_citations_valid']) is not bool
                or type(case['expected_quote_integrity']) is not bool
                or not isinstance(case['citations'], list)
                or any(not isinstance(c, str) or not c.strip() for c in case['citations'])
                or not isinstance(case['evidence'], list)
                or any(not isinstance(e, dict) or set(e) != {'source_id', 'quote'}
                       or any(not isinstance(e[k], str) or not e[k].strip() for k in ('source_id', 'quote'))
                       for e in case['evidence'])):
            raise ValueError('Invalid claim fixture.')
        seen.add(case['id'])
        corpus = indexes[case['fixture']]
        spans = case['evidence']
        quote_integrity = all(e['source_id'] in corpus and e['quote'] in corpus[e['source_id']]['text']
                              for e in spans)
        evidence_ids = {e['source_id'] for e in spans}
        cited = case['citations']
        citations_valid = (bool(cited) and len(cited) == len(set(cited))
                           and set(cited) == evidence_ids and set(cited).issubset(corpus))
        passed = (quote_integrity == case['expected_quote_integrity']
                  and citations_valid == case['expected_citations_valid'])
        results.append({'id': case['id'], 'label': case['support_label'],
                        'citation_mapping_valid': citations_valid, 'quote_integrity': quote_integrity,
                        'structural_checks_passed': passed})
    return {'metric': 'fixture source spans and citation mapping only',
            'passed': sum(row['structural_checks_passed'] for row in results),
            'total': len(results), 'cases': results,
            'limitations': ('Support labels are curated, not independently human-verified. '
                            'This checks quoted spans and source IDs, not semantic support, '
                            'answer quality, model performance, or action safety.')}


if __name__ == '__main__':
    report = run()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report['passed'] == report['total'] else 1)
