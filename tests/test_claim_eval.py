import json
from pathlib import Path
import tempfile
import unittest

from core.claim_eval import CASES, run


class ClaimFixtureTests(unittest.TestCase):
    def test_curated_fixtures_and_negative_labels(self):
        report = run()
        self.assertEqual(report['passed'], report['total'])
        by_id = {case['id']: case for case in report['cases']}
        self.assertEqual(by_id['negated-allowance']['label'], 'contradicted')
        self.assertEqual(by_id['maternity-partial']['label'], 'partially_supported')
        self.assertFalse(by_id['invented-citation']['citation_mapping_valid'])
        self.assertFalse(by_id['misattributed-citation']['citation_mapping_valid'])
        self.assertIn('not semantic support', report['limitations'])

    def test_wrong_span_fails_expected_integrity(self):
        cases = json.loads(CASES.read_text(encoding='utf-8'))
        cases[0]['evidence'][0]['quote'] = 'a sentence not present in the policy'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.json'
            path.write_text(json.dumps(cases), encoding='utf-8')
            report = run(path)
        self.assertFalse(report['cases'][0]['quote_integrity'])
        self.assertFalse(report['cases'][0]['structural_checks_passed'])

    def test_invalid_types_and_duplicate_ids_rejected(self):
        cases = json.loads(CASES.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.json'
            for invalid in [cases + [cases[0]], [dict(cases[0], citations=[{}])],
                            [dict(cases[0], support_label=['supported'])]]:
                with self.subTest(invalid=invalid):
                    path.write_text(json.dumps(invalid), encoding='utf-8')
                    with self.assertRaises(ValueError):
                        run(path)


if __name__ == '__main__':
    unittest.main()
