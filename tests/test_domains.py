import json
from pathlib import Path
import tempfile
import unittest

from core.domains import catalog, load_policies
from core.runtime import ROOT
from core.service import AnswerService
from core.storage import Store
from core.lease import DatabaseLease


class DomainTests(unittest.TestCase):
    def test_database_lease_rejects_other_server_and_releases(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'shared.db'
            with DatabaseLease(path):
                with self.assertRaises(ValueError):
                    with DatabaseLease(path):
                        self.fail('Second lease acquired')
            with DatabaseLease(path):
                pass
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.paths = {}
        for domain in catalog():
            path = Path(self.tmp.name) / (domain + '.db')
            with Store(path) as store:
                store.index_policies(load_policies(domain))
            self.paths[domain] = path

    def test_both_domains_use_same_service_with_isolated_evidence(self):
        self.assertIn('it', self.paths)
        service = AnswerService(self.paths['hr'], domain_paths=self.paths)
        hr = service.ask('annual leave', domain='hr')
        it = service.ask('password reset', domain='it')
        self.assertTrue(hr['evidence'])
        self.assertTrue(it['evidence'])
        self.assertTrue(all(e['id'].startswith('it-') for e in it['evidence']))
        self.assertEqual(service.ask('annual leave', domain='it')['status'], 'no_evidence')
        self.assertEqual(service.ask('password reset', domain='hr')['status'], 'no_evidence')
        for question in ['How do I reset my password on paid leave?',
                         'How do I reset my password before taking leave?']:
            self.assertIn('it-password-reset', [e['id'] for e in service.ask(question, domain='it')['evidence']])
        for invalid in ['../hr', 'finance', [], None]:
            with self.assertRaises(ValueError):
                service.ask('test', domain=invalid)

    def test_it_retrieval_cases(self):
        service = AnswerService(self.paths['hr'], domain_paths=self.paths)
        cases = json.loads((ROOT / 'domains/it/eval_cases.json').read_text(encoding='utf-8'))
        for case in cases:
            with self.subTest(case=case['id']):
                output = service.ask(case['query'], domain='it')
                ids = {e['id'] for e in output['evidence']}
                if case['expect_abstain']:
                    self.assertFalse(ids)
                else:
                    self.assertTrue(set(case['expected_ids']).issubset(ids))

    def test_model_budget_shared_across_domains_and_no_ticket_actions(self):
        class Model:
            model = 'fixture'
            def answer(self, question, evidence):
                return {'status': 'answered', 'answer': 'Synthetic answer.', 'citations': [evidence[0]['id']]}
        service = AnswerService(self.paths['hr'], Model(), call_limit=1, domain_paths=self.paths)
        result = service.ask('password reset', 'model', 'it')
        self.assertEqual(result['status'], 'answered')
        with self.assertRaises(ValueError):
            service.ask('annual leave', 'model', 'hr')
        for path in self.paths.values():
            with Store(path) as store:
                self.assertEqual(store.ticket_count(), 0)
