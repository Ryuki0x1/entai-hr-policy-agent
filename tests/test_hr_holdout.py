"""Offline retrieval checks for labelled, fictional HR questions.

These cases record the current keyword baseline's evidence lookup, not whether
an answer is semantically correct or whether missing evidence is policy truth.
"""

import json
from pathlib import Path
import tempfile
import unittest

from core.runtime import PolicyAssistant, ROOT, load_hr_policies
from core.storage import Store


CASES_PATH = ROOT / 'domains/hr/holdout_cases.json'


class HrRetrievalHoldoutTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(Path(self.tmp.name) / 'hr.db')
        self.addCleanup(self.store.close)
        self.store.index_policies(load_hr_policies())
        self.assistant = PolicyAssistant(self.store, expand_synonyms=False)

    def test_labelled_cases_have_unique_ids_and_known_retrieval_labels(self):
        cases = json.loads(CASES_PATH.read_text(encoding='utf-8'))
        ids = [case['id'] for case in cases]
        policy_ids = {policy['id'] for policy in load_hr_policies()}

        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual({case['category'] for case in cases}, {
            'paraphrase', 'unsupported_detail', 'mixed_request', 'ambiguous_request'
        })
        for case in cases:
            with self.subTest(case=case['id']):
                self.assertTrue(case['question'].strip())
                self.assertTrue(set(case['expected_evidence_ids']).issubset(policy_ids))

    def test_retrieval_matches_recorded_offline_observations(self):
        cases = json.loads(CASES_PATH.read_text(encoding='utf-8'))
        for case in cases:
            with self.subTest(case=case['id']):
                result = self.assistant.ask(case['question'])
                actual_ids = {item['id'] for item in result['evidence']}
                self.assertEqual(actual_ids, set(case['expected_evidence_ids']))
                self.assertEqual(result['status'],
                                 'evidence_found' if actual_ids else 'no_evidence')

    def test_unsupported_detail_retrieval_is_not_treated_as_answer_support(self):
        case = next(item for item in json.loads(CASES_PATH.read_text(encoding='utf-8'))
                    if item['id'] == 'annual-accrual-unsupported-detail')
        result = self.assistant.ask(case['question'])

        # Retrieval returns the related policy. The baseline has no entailment
        # check and therefore cannot decide whether monthly accrual is stated.
        self.assertEqual([item['id'] for item in result['evidence']], ['annual-leave'])
        self.assertNotIn('answer', result)


if __name__ == '__main__':
    unittest.main()
