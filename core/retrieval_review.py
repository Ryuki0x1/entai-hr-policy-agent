"""Offline labelled retrieval diagnostic; measures sources, not answer quality.

The examples were authored by a developer, not by an independent human. They
subsequently informed retrieval tuning and are not a held-out benchmark.
"""
import json
import tempfile
from pathlib import Path

from core.runtime import ROOT, PolicyAssistant, load_hr_policies
from core.storage import Store

CASES = ROOT / 'domains/hr/retrieval_review_v1.json'


def run(cases_path=CASES):
    cases = json.loads(Path(cases_path).read_text(encoding='utf-8'))
    known = {p['id'] for p in load_hr_policies()}
    if not isinstance(cases, list) or not cases:
        raise ValueError('Cases must be a nonempty list.')
    seen = set()
    for c in cases:
        if (not isinstance(c, dict) or set(c) != {'id', 'question', 'kind', 'relevant_ids'}
                or not isinstance(c['id'], str) or not c['id'].strip() or c['id'] in seen
                or not isinstance(c['question'], str) or not c['question'].strip()
                or not isinstance(c['kind'], str) or c['kind'] not in {'supported', 'mixed', 'missing', 'partial'}
                or not isinstance(c['relevant_ids'], list)
                or any(not isinstance(x, str) or x not in known for x in c['relevant_ids'])
                or len(set(c['relevant_ids'])) != len(c['relevant_ids'])
                or ((c['kind'] == 'missing') != (not c['relevant_ids']))):
            raise ValueError('Invalid case or relevance labels.')
        seen.add(c['id'])
    rows = []
    with tempfile.TemporaryDirectory(prefix='entai-retrieval-review-') as tmp:
        with Store(Path(tmp) / 'index.db') as store:
            store.index_policies(load_hr_policies())
            models = {'original': PolicyAssistant(store, expand_synonyms=False),
                      'current': PolicyAssistant(store)}
            for c in cases:
                expected = set(c['relevant_ids'])
                results = {}
                for name, assistant in models.items():
                    returned = [p['id'] for p in assistant.ask(c['question'])['evidence']]
                    found = expected & set(returned)
                    results[name] = {'retrieved': returned, 'relevant_found': sorted(found),
                                     'missing': sorted(expected - set(returned)),
                                     'extra': sorted(set(returned) - expected)}
                rows.append({'id': c['id'], 'kind': c['kind'], 'expected': c['relevant_ids'], **results})
    summaries = {}
    for name in ('original', 'current'):
        tp = sum(len(r[name]['relevant_found']) for r in rows)
        retrieved = sum(len(r[name]['retrieved']) for r in rows)
        relevant = sum(len(r['expected']) for r in rows)
        absent = [r for r in rows if r['kind'] == 'missing']
        summaries[name] = {'micro_precision': round(tp / retrieved, 3) if retrieved else None,
                           'micro_recall': round(tp / relevant, 3) if relevant else None,
                           'exact_cases': sum(not r[name]['missing'] and not r[name]['extra'] for r in rows),
                           'cases': len(rows), 'missing_topic_no_hits': sum(not r[name]['retrieved'] for r in absent),
                           'missing_topic_cases': len(absent)}
    return {'summary': summaries, 'cases': rows,
            'limitations': 'Developer-authored synthetic cases used for tuning, not independently labelled. '
            'Source relevance is not answerability, claim support, safe abstention, or model accuracy.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
