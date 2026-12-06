"""Offline retrieval evaluation for the fictional prepared policy pack.

Run `python -m core.pack_eval`. This never calls a model; it cannot determine
whether an answer is faithful, abstains appropriately, or is safe to act on.
"""

import json
from pathlib import Path
import tempfile

from core.policy_import import preview
from core.policy_snapshots import SnapshotStore
from core.runtime import ROOT, PolicyAssistant
from core.storage import Store


PACK = ROOT / 'domains/hr/examples/northstar-prepared-policy-pack.md'
CASES = ROOT / 'domains/hr/examples/prepared-pack-eval.json'


def run(pack_path=PACK, cases_path=CASES):
    review = preview([pack_path], '2026-01 fictional')
    policies = review['policies']
    cases = json.loads(Path(cases_path).read_text(encoding='utf-8'))
    if not isinstance(cases, list) or not cases:
        raise ValueError('Evaluation cases must be a nonempty list.')
    known = {p['id'] for p in policies}
    seen = set()
    for case in cases:
        if (not isinstance(case, dict) or set(case) != {'id', 'kind', 'question', 'relevant_ids', 'review_note'}
                or not isinstance(case['id'], str) or not case['id'].strip() or case['id'] in seen
                or not isinstance(case['kind'], str) or case['kind'] not in {'supported', 'partial', 'missing'}
                or not isinstance(case['question'], str) or not case['question'].strip()
                or not isinstance(case['review_note'], str) or not case['review_note'].strip()
                or not isinstance(case['relevant_ids'], list)
                or any(not isinstance(value, str) or value not in known for value in case['relevant_ids'])
                or len(case['relevant_ids']) != len(set(case['relevant_ids']))
                or (case['kind'] == 'missing') != (len(case['relevant_ids']) == 0)):
            raise ValueError('Invalid evaluation case or source label.')
        seen.add(case['id'])
    rows = []
    with tempfile.TemporaryDirectory(prefix='entai-pack-eval-') as tmp:
        workspace = Path(tmp) / 'workspace'
        with SnapshotStore(workspace) as snapshots:
            published = snapshots.publish(review, review['review_digest'])
        with SnapshotStore(workspace) as snapshots:
            active = snapshots.active()
            if active is None or active['id'] != published['id']:
                raise ValueError('Active snapshot was not preserved.')
            verified_policies = snapshots.get_policies(published['id'])
        with Store(Path(tmp) / 'evaluation.db') as store:
            store.index_policies(verified_policies)
            assistant = PolicyAssistant(store)
            for case in cases:
                actual = [item['id'] for item in assistant.ask(case['question'])['evidence']]
                relevant = set(case['relevant_ids'])
                missing = sorted(relevant - set(actual))
                extra = sorted(set(actual) - relevant)
                passed = not missing and not extra
                rows.append({'id': case['id'], 'kind': case['kind'], 'retrieved': actual,
                             'expected': case['relevant_ids'], 'missing': missing, 'extra': extra,
                             'retrieval_passed': passed, 'review_note': case['review_note']})
    return {'metric': 'exact labelled document retrieval only',
            'passed': sum(row['retrieval_passed'] for row in rows), 'total': len(rows),
            'cases': rows, 'limitations': ('Small synthetic cases; a partial case checks retrieval only, '
                'not whether missing details are recognized. No model, claim support or action safety evaluated.')}


if __name__ == '__main__':
    report = run()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report['passed'] == report['total'] else 1)
