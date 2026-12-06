import json
from pathlib import Path
import tempfile
import unittest

from core.retrieval_review import run


class RetrievalReviewTests(unittest.TestCase):
    def test_comparison_is_reproducible_and_includes_error_counts(self):
        first = run()
        self.assertEqual(first, run())
        self.assertEqual(first['summary']['current']['cases'], 12)
        self.assertTrue(all('extra' in row['current'] and 'missing' in row['current']
                            for row in first['cases']))
        self.assertIn('not independently labelled', first['limitations'])

    def test_rejects_unknown_source_and_invalid_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.json'
            case = {'id': 'one', 'question': 'question', 'kind': 'supported', 'relevant_ids': ['invented']}
            path.write_text(json.dumps([case]), encoding='utf-8')
            with self.assertRaises(ValueError):
                run(path)
            case['kind'] = []
            path.write_text(json.dumps([case]), encoding='utf-8')
            with self.assertRaises(ValueError):
                run(path)


if __name__ == '__main__':
    unittest.main()
