"""Synthetic retrieval tuning cases; no model calls.

These cases initially challenged a previous version, but informed later
synonym choices and must not be presented as a held-out evaluation.
"""

import json
import tempfile
from pathlib import Path

from core.runtime import ROOT, PolicyAssistant, load_hr_policies
from core.storage import Store


def run():
    cases = json.loads((ROOT / 'domains/hr/retrieval_challenge.json').read_text(encoding='utf-8'))
    policies = load_hr_policies()
    known = {p['id'] for p in policies}
    ids = [c['id'] for c in cases]
    if len(set(ids)) != len(ids) or not cases or any(not set(c['relevant_ids']) <= known for c in cases):
        raise ValueError('Challenge requires unique IDs and known policy labels.')
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        with Store(Path(tmp) / 'challenge.db') as store:
            store.index_policies(policies)
            assistant = PolicyAssistant(store)
            for case in cases:
                actual = [e['id'] for e in assistant.ask(case['question'])['evidence']]
                expected = set(case['relevant_ids'])
                rows.append({'id': case['id'], 'kind': case['kind'], 'relevant': sorted(expected),
                             'retrieved': actual, 'missing': sorted(expected - set(actual)),
                             'extra': sorted(set(actual) - expected)})
    supported = [r for r in rows if r['relevant']]
    absent = [r for r in rows if not r['relevant']]
    return {'cases': rows, 'supported_cases_with_all_relevant': sum(not r['missing'] for r in supported),
            'supported_cases': len(supported), 'absent_cases_without_hits': sum(not r['retrieved'] for r in absent),
            'absent_cases': len(absent), 'cases_with_extra_sources': sum(bool(r['extra']) for r in rows),
            'limitations': 'Small synthetic tuning set used to improve this retriever; not an independent evaluation. Retrieval does not establish claim support.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
