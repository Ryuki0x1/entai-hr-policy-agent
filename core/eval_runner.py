"""Small retrieval regression set, not an answer-quality or agent safety benchmark."""

import json
import tempfile
from pathlib import Path

from core.runtime import ROOT, PolicyAssistant, load_hr_policies
from core.storage import Store


def run() -> dict:
    cases = json.loads((ROOT / 'domains/hr/eval_cases.json').read_text(encoding='utf-8'))
    if not cases:
        raise ValueError('Evaluation cases must not be empty.')
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        with Store(Path(tmp) / 'eval.db') as store:
            store.index_policies(load_hr_policies())
            assistant = PolicyAssistant(store)
            for case in cases:
                result = assistant.ask(case['query'])
                actual = [item['id'] for item in result['evidence']]
                passed = (not actual if case['expect_abstain'] else
                          bool(case['expected_ids']) and set(case['expected_ids']).issubset(actual))
                rows.append({'id': case['id'], 'passed': passed, 'retrieved': actual})
    return {'metric': 'retrieval regression only', 'passed': sum(r['passed'] for r in rows),
            'total': len(rows), 'cases': rows}


if __name__ == '__main__':
    report = run()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report['passed'] == report['total'] else 1)
