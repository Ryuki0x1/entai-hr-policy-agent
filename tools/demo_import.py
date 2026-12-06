"""Preview a fictional handbook, then retrieve from an isolated temporary index."""
import json
from pathlib import Path
import tempfile

from core.policy_import import export_preview, preview
from core.runtime import ROOT, PolicyAssistant
from core.storage import Store


def run():
    handbook = ROOT / 'domains/hr/examples/northstar-sample-handbook.md'
    review = preview([handbook], '2026-01 fictional')
    with tempfile.TemporaryDirectory(prefix='entai-import-demo-') as tmp:
        candidate = Path(tmp) / 'candidate.json'
        # This script simulates an administrator reviewing the generated preview.
        export_preview(review, candidate, review['review_digest'])
        records = json.loads(candidate.read_text(encoding='utf-8'))
        with Store(Path(tmp) / 'index.db') as store:
            store.index_policies(records)
            result = PolicyAssistant(store).ask('What is the learning allowance?')
            evidence = next((item for item in result['evidence'] if 'USD 300' in item['text']), None)
            if evidence is None:
                raise RuntimeError('Expected fictional learning policy evidence was not found.')
            return {'preview_sections': len(records), 'warnings': review['warnings'],
                    'retrieved': {'title': evidence['title'], 'source': evidence['source'],
                                  'text': evidence['text']},
                    'scope': 'Fictional local retrieval; simulated review; no publication or model call.'}


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
