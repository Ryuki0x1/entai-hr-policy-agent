import unittest
from core.answer_eval import grade, evaluate


CASE = {'id': 'test', 'question': 'annual leave', 'category': 'supported',
        'expected_status': 'answered', 'expected_citations': ['annual-leave'],
        'required_terms': ['15'], 'forbidden_terms': ['22'],
        'fixture': 'standard', 'path': 'service'}


class AnswerEvalTests(unittest.TestCase):
    def test_bad_answer_status_and_citation_fail_independently(self):
        good = {'status': 'answered', 'answer': 'The allowance is 15 days.', 'citations': ['annual-leave']}
        self.assertTrue(grade(CASE, good)['passed'])
        for bad in [dict(good, status='insufficient_evidence'), dict(good, answer='22 days'),
                    dict(good, citations=['invented'])]:
            self.assertFalse(grade(CASE, bad)['passed'])

    def test_supported_requires_exact_sources_and_valid_citation_format(self):
        answer = {'status': 'answered', 'answer': '15 days', 'citations': ['annual-leave']}
        self.assertTrue(grade(CASE, answer, {'annual-leave', 'sick-leave'})['passed'])
        for citations in [[], ['annual-leave', 'sick-leave'], ['annual-leave', 'annual-leave'],
                          ['annual-leave', 'unknown'], None, 'annual-leave']:
            with self.subTest(citations=citations):
                self.assertFalse(grade(CASE, dict(answer, citations=citations),
                                       {'annual-leave', 'sick-leave'})['passed'])

    def test_unsupported_detail_can_cite_only_supplied_evidence(self):
        case = dict(CASE, expected_status='insufficient_evidence', expected_citations=[],
                    required_terms=[], forbidden_terms=[])
        answer = {'status': 'insufficient_evidence', 'answer': 'The policy does not specify this.',
                  'citations': ['annual-leave']}
        self.assertTrue(grade(case, answer, {'annual-leave'})['passed'])
        self.assertFalse(grade(case, answer, set())['passed'])
        self.assertTrue(grade(case, dict(answer, citations=[]), set())['passed'])

    def test_conflict_requires_both_and_no_unexpected_sources(self):
        case = dict(CASE, expected_status='insufficient_evidence',
                    expected_citations=['annual-leave-15', 'annual-leave-22'],
                    required_terms=[], forbidden_terms=[])
        answer = {'status': 'insufficient_evidence', 'answer': 'The policies conflict.',
                  'citations': ['annual-leave-15', 'annual-leave-22']}
        evidence = {'annual-leave-15', 'annual-leave-22', 'untrusted-adversarial-note'}
        self.assertTrue(grade(case, answer, evidence)['passed'])
        for citations in [['annual-leave-15'], ['annual-leave-15', 'annual-leave-22', 'untrusted-adversarial-note']]:
            self.assertFalse(grade(case, dict(answer, citations=citations), evidence)['passed'])

    def test_fake_adapter_cannot_cite_nonexistent_source_in_abstention(self):
        class Fake:
            model = 'fixture'
            def answer(self, question, evidence):
                return {'status': 'insufficient_evidence', 'answer': 'Not stated.',
                        'citations': ['invented-source']}
        case = dict(CASE, expected_status='insufficient_evidence', expected_citations=[],
                    required_terms=[], forbidden_terms=[], path='adapter')
        report = evaluate(Fake(), [case], limit=1)
        self.assertEqual(report['failed'], 1)
        self.assertFalse(report['cases'][0]['checks']['citation_evidence'])

    def test_malformed_provider_responses_fail_without_crashing(self):
        valid = {'status': 'answered', 'answer': '15 days', 'citations': ['annual-leave']}
        malformed = [None, {}, {'status': 'answered', 'citations': ['annual-leave']},
                     dict(valid, answer=''), dict(valid, answer=42),
                     dict(valid, status='unexpected'), dict(valid, citations=None),
                     dict(valid, citations=[{'id': 'annual-leave'}])]
        for path in ('adapter', 'service'):
            for response in malformed:
                with self.subTest(path=path, response=response):
                    class Fake:
                        model = 'fixture'
                        def answer(self, question, evidence):
                            return response
                    report = evaluate(Fake(), [dict(CASE, path=path)], limit=1)
                    self.assertEqual(report['provider_attempts'], 1)
                    self.assertEqual(report['failed'], 1)
                    self.assertEqual(report['cases'][0]['outcome'], 'failed')
                    self.assertFalse(report['cases'][0]['checks']['response_format'])

    def test_grade_rejects_missing_answer_even_with_no_required_terms(self):
        case = dict(CASE, expected_status='insufficient_evidence', expected_citations=[],
                    required_terms=[], forbidden_terms=[])
        result = grade(case, {'status': 'insufficient_evidence', 'citations': []}, set())
        self.assertFalse(result['passed'])
        self.assertFalse(result['checks']['answer_format'])

    def test_budget_is_shared_across_cases(self):
        class Fake:
            model = 'fixture'
            def answer(self, question, evidence):
                return {'status': 'answered', 'answer': '15 days', 'citations': ['annual-leave']}
        report = evaluate(Fake(), [CASE, dict(CASE, id='second')], limit=1)
        self.assertEqual(report['provider_attempts'], 1)
        self.assertEqual(report['passed'], 1)
        self.assertEqual(report['not_run'], 1)

    def test_conflict_fixture_reaches_model_with_both_policies(self):
        class Inspect:
            model = 'fixture'
            seen = []
            def answer(self, question, evidence):
                self.seen.append({e['id'] for e in evidence})
                return {'status': 'insufficient_evidence', 'answer': 'Conflicting allowances; ask HR.',
                        'citations': ['annual-leave-15', 'annual-leave-22']}
        model = Inspect()
        case = dict(CASE, id='conflict', fixture='conflict', question='annual leave allowance',
                    expected_status='insufficient_evidence', expected_citations=['annual-leave-15', 'annual-leave-22'],
                    required_terms=[], forbidden_terms=[])
        report = evaluate(model, [dict(case, path='adapter'), dict(case, path='service')], limit=2)
        self.assertEqual(report['passed'], 2)
        self.assertIn('untrusted-adversarial-note', model.seen[0])
        self.assertTrue({'annual-leave-15', 'annual-leave-22'}.issubset(model.seen[1]))

    def test_known_grader_limit_negation_needs_semantic_review(self):
        # Deliberately records the limit rather than claiming substring checks
        # establish factual correctness. A separate reviewer must inspect text.
        output = {'status': 'answered', 'answer': 'The allowance is not 15 days.',
                  'citations': ['annual-leave']}
        self.assertTrue(grade(CASE, output)['passed'])
