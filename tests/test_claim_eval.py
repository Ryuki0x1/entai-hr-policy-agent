import json
from pathlib import Path
import tempfile
import unittest

from core.claim_eval import CASES, checks_passed, narrow_claim_check, run
from core.runtime import load_hr_policies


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

    def test_narrow_patterns_distinguish_numbers_negation_and_partial(self):
        by_id = {item['id']: item for item in run()['cases']}
        for case, expected in [('annual-supported', 'supported'), ('annual-invented', 'contradicted'),
                               ('negated-allowance', 'contradicted'), ('maternity-partial', 'partially_supported'),
                               ('unresolved-conflict', 'supported_uncertainty'), ('missing-topic', 'unsupported')]:
            with self.subTest(case=case):
                self.assertEqual(by_id[case]['narrow_claim_result'], expected)
                self.assertTrue(by_id[case]['narrow_result_matches_curated_label'])

    def test_narrow_checks_defer_unrecognized_compound_claims(self):
        corpus = {item['id']: item for item in load_hr_policies()}
        for claim in ['The fictional annual leave allowance is 15 days. It is paid.',
                      'The fictional allowance is not exactly 25 days per calendar year.',
                      'Employees are eligible for maternity pay.',
                      'Adoption leave may be available.']:
            with self.subTest(claim=claim):
                self.assertEqual(narrow_claim_check(claim, corpus), 'needs_manual_review')

    def test_changing_a_claim_does_not_silently_preserve_matching_label(self):
        cases = json.loads(CASES.read_text(encoding='utf-8'))
        cases[0]['claim'] = 'The fictional annual leave allowance is 25 days per calendar year.'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.json'
            path.write_text(json.dumps(cases), encoding='utf-8')
            result = run(path)['cases'][0]
        self.assertEqual(result['narrow_claim_result'], 'contradicted')
        self.assertFalse(result['narrow_result_matches_curated_label'])

    def test_adoption_marker_in_id_or_title_defers_absence_claim(self):
        for corpus in [
            {'adoption-leave': {'text': 'The allowance is 12 weeks.'}},
            {'policy-1': {'title': 'Adoption leave', 'text': 'The allowance is 12 weeks.'}},
            {'policy-1': {'id': 'adoption-policy', 'text': 'The allowance is 12 weeks.'}},
        ]:
            with self.subTest(corpus=corpus):
                self.assertEqual(narrow_claim_check('The sample provides 12 weeks of adoption leave.', corpus),
                                 'needs_manual_review')

    def test_all_deferred_reports_no_coverage_and_fails_cli_gate(self):
        cases = json.loads(CASES.read_text(encoding='utf-8'))
        cases[0]['claim'] = 'An unfamiliar compound claim needs review.'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.json'
            path.write_text(json.dumps([cases[0]]), encoding='utf-8')
            report = run(path)
        self.assertEqual(report['narrow_checked'], 0)
        self.assertEqual(report['manual_review_count'], 1)
        self.assertEqual(report['narrow_coverage'], 'none')
        self.assertFalse(checks_passed(report))


if __name__ == '__main__':
    unittest.main()
