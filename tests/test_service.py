import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from langsmith.run_helpers import get_tracing_context

from core.config import configured_model, settings
from core.models import ModelError
from core.runtime import load_hr_policies
from core.service import AnswerService
from core.storage import Store


class FakeModel:
    model = 'test-model'

    def __init__(self):
        self.calls = 0

    def answer(self, question, evidence):
        self.calls += 1
        return {'status': 'answered', 'answer': 'Fifteen days in this synthetic policy.',
                'citations': [evidence[0]['id']]}


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'test.db'
        with Store(self.path) as store:
            store.index_policies(load_hr_policies())

    def test_model_grounded_path_and_budget(self):
        model = FakeModel()
        service = AnswerService(self.path, model, call_limit=1)
        result = service.ask('annual leave', 'model')
        self.assertEqual(result['status'], 'answered')
        self.assertIn(result['citations'][0], [e['id'] for e in result['evidence']])
        with self.assertRaises(ValueError):
            service.ask('annual leave', 'model')
        self.assertEqual(model.calls, 1)
        with Store(self.path) as store:
            self.assertEqual(store.ticket_count(), 0)

    def test_abstain_without_provider_call(self):
        model = FakeModel()
        result = AnswerService(self.path, model).ask('cryptocurrency', 'model')
        self.assertEqual(result['status'], 'insufficient_evidence')
        self.assertEqual(model.calls, 0)

    def test_missing_model_and_failure_do_not_masquerade_as_answers(self):
        self.assertEqual(AnswerService(self.path).ask('annual leave', 'model')['status'], 'model_unavailable')
        class Broken(FakeModel):
            def answer(self, question, evidence):
                raise ModelError('secret-provider-detail')
        result = AnswerService(self.path, Broken()).ask('annual leave', 'model')
        self.assertEqual(result['status'], 'model_unavailable')
        self.assertNotIn('secret-provider-detail', str(result))

    def test_config_gates_model(self):
        for config in [{}, {'GEMINI_API_KEY': 'test'},
                       {'GEMINI_API_KEY': 'test', 'FREE_TIER_CONFIRMED': 'true', 'GEMINI_MODEL': 'paid-model'}]:
            self.assertIsNone(configured_model(config))

    def test_inherited_hosted_tracing_is_disabled_in_graph(self):
        class TraceCheckingModel(FakeModel):
            def answer(self, question, evidence):
                if get_tracing_context().get('enabled') is not False:
                    raise AssertionError('Hosted tracing must be disabled inside the graph')
                return super().answer(question, evidence)

        with patch.dict('os.environ', {'LANGSMITH_TRACING': 'true'}):
            result = AnswerService(self.path, TraceCheckingModel()).ask('annual leave', 'model')
        self.assertEqual(result['status'], 'answered')
