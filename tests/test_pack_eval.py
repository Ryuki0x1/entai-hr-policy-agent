import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.pack_eval import PACK, run


class PreparedPackEvaluationTests(unittest.TestCase):
    def test_fictional_pack_runs_with_partial_and_missing_cases(self):
        report = run()
        self.assertEqual({row['kind'] for row in report['cases']}, {'supported', 'partial', 'missing'})
        self.assertEqual(report['total'], len(report['cases']))
        self.assertIn('No model', report['limitations'])
        partial = next(row for row in report['cases'] if row['kind'] == 'partial')
        self.assertIn('cannot verify abstention', partial['review_note'])

    def test_unexpected_retrieval_is_reported_as_failure(self):
        with patch('core.pack_eval.PolicyAssistant.ask', return_value={'evidence': [{'id': 'unrelated'}]}):
            report = run()
        self.assertEqual(report['passed'], 0)
        self.assertIn('unrelated', report['cases'][0]['extra'])
        self.assertTrue(report['cases'][0]['missing'])

    def test_unknown_or_duplicate_case_labels_fail_fast(self):
        bad = {'id': 'one', 'kind': 'supported', 'question': 'Question?',
               'relevant_ids': ['unknown'], 'review_note': 'fictional'}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.json'
            path.write_text(json.dumps([bad]), encoding='utf-8')
            with self.assertRaises(ValueError):
                run(PACK, path)
            bad['kind'] = []
            path.write_text(json.dumps([bad]), encoding='utf-8')
            with self.assertRaises(ValueError):
                run(PACK, path)
            bad['kind'] = 'supported'
            bad['relevant_ids'] = ['northstar-prepared-policy-pack-1']
            path.write_text(json.dumps([bad, bad]), encoding='utf-8')
            with self.assertRaises(ValueError):
                run(PACK, path)


if __name__ == '__main__':
    unittest.main()
