"""Measure labelled HR retrieval recall without calling a model or network."""

import json
import tempfile
from pathlib import Path

from core.runtime import ROOT, PolicyAssistant, load_hr_policies
from core.storage import Store


# Relevance labels refer to policy evidence, not the baseline's observed output.
# The ambiguous generic-leave question is excluded: it needs clarification.
RELEVANT = {
    'sick-days-close-paraphrase': ['sick-leave'],
    'annual-carryover-vacation-paraphrase': ['annual-leave'],
    'domestic-hotel-cost-paraphrase': ['hotel-accommodation'],
    'annual-accrual-unsupported-detail': ['annual-leave'],
    'maternity-weeks-supported-policy': ['maternity-leave'],
    'annual-and-sick-leave-mixed': ['annual-leave', 'sick-leave'],
    'international-meal-allowance-paraphrase': ['meals'],
}
EXCLUDED = {'generic-leave-ambiguous': 'Requires clarification before selecting a policy.'}


def run() -> dict:
    cases = json.loads((ROOT / 'domains/hr/holdout_cases.json').read_text(encoding='utf-8'))
    by_id = {case['id']: case for case in cases}
    if (len(by_id) != len(cases) or set(RELEVANT) & set(EXCLUDED)
            or set(by_id) != set(RELEVANT) | set(EXCLUDED)):
        raise ValueError('Holdout case IDs must be unique and explicitly labelled or excluded.')
    known = {policy['id'] for policy in load_hr_policies()}
    if any(not set(ids) <= known for ids in RELEVANT.values()):
        raise ValueError('Unknown policy in relevance labels.')
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        with Store(Path(tmp) / 'holdout.db') as store:
            store.index_policies(load_hr_policies())
            baseline = PolicyAssistant(store, expand_synonyms=False)
            assistant = PolicyAssistant(store)
            for case_id, expected in RELEVANT.items():
                actual = [item['id'] for item in assistant.ask(by_id[case_id]['question'])['evidence']]
                original = [item['id'] for item in baseline.ask(by_id[case_id]['question'])['evidence']]
                found = sorted(set(expected) & set(actual))
                rows.append({'id': case_id, 'relevant': expected, 'retrieved': actual,
                             'baseline_retrieved': original, 'found': found,
                             'baseline_recall': len(set(expected) & set(original)) / len(expected),
                             'recall': len(found) / len(expected)})
    return {'metric': 'policy document recall (synthetic HR tuning cases)',
            'macro_recall': round(sum(row['recall'] for row in rows) / len(rows), 3),
            'baseline_macro_recall': round(sum(row['baseline_recall'] for row in rows) / len(rows), 3),
            'full_recall_cases': sum(row['recall'] == 1 for row in rows),
            'total_cases': len(rows), 'excluded': EXCLUDED, 'cases': rows,
            'limitation': 'These cases informed tuning and are not an independent holdout. Evidence relevance is not answer correctness or claim support.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
