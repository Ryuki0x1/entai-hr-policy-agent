import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from core.models import GeminiModel, LocalModel, ModelError


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def gemini(result, reason='completed'):
    return json.dumps({'status': reason, 'steps': [{'type': 'model_output', 'content': [
        {'type': 'text', 'text': json.dumps(result)}]}]}).encode()


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.evidence = [{'id': 'policy-1', 'text': 'Synthetic policy.'}]
        self.valid = {'status': 'answered', 'answer': 'Synthetic answer.', 'citations': ['policy-1']}

    def test_gemini_request_and_valid_response(self):
        model = GeminiModel('gemini-test', 'secret-test-key')
        with patch.object(model._opener, 'open', return_value=Response(gemini(self.valid))) as opened:
            self.assertEqual(model.answer('What applies?', self.evidence), self.valid)
        request = opened.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, 'https://generativelanguage.googleapis.com/v1/interactions')
        self.assertNotIn('tools', payload)
        self.assertIs(payload['store'], False)
        self.assertEqual(payload['model'], 'gemini-test')
        self.assertEqual(payload['response_format']['mime_type'], 'application/json')
        self.assertEqual(json.loads(payload['input'])['evidence'], self.evidence)
        self.assertEqual(opened.call_args.kwargs['timeout'], 90)

    def test_gemini_rejects_invalid_results_and_incomplete(self):
        model = GeminiModel('gemini-test', 'key')
        invalid = [dict(self.valid, citations=['invented']), dict(self.valid, citations=[]),
                   dict(self.valid, answer=123), dict(self.valid, extra=True)]
        for response in [*(gemini(item) for item in invalid), gemini(self.valid, 'incomplete'), b'{}', b'x' * 1048577]:
            with self.subTest(response=response[:40]), patch.object(model._opener, 'open', return_value=Response(response)):
                with self.assertRaises(ModelError):
                    model.answer('Question?', self.evidence)

    def test_errors_do_not_leak_provider_response(self):
        model = GeminiModel('gemini-test', 'key')
        error = HTTPError('https://example.test', 429, 'secret', {}, None)
        with patch.object(model._opener, 'open', side_effect=error):
            with self.assertRaises(ModelError) as caught:
                model.answer('Question?', self.evidence)
        self.assertNotIn('secret', str(caught.exception))

    def test_safe_error_categories(self):
        model = GeminiModel('gemini-test', 'secret-test-key')
        cases = [(HTTPError('https://example.test', 429, 'sensitive body', {}, None), 'http_error', 429),
                 (TimeoutError('secret'), 'timeout', None),
                 (URLError(TimeoutError('secret')), 'timeout', None),
                 (URLError('secret connection detail'), 'network_error', None)]
        for error, code, status in cases:
            with self.subTest(code=code), patch.object(model._opener, 'open', side_effect=error):
                with self.assertRaises(ModelError) as caught:
                    model.answer('Question?', self.evidence)
                self.assertEqual((caught.exception.code, caught.exception.http_status), (code, status))
                self.assertNotIn('secret', str(caught.exception))

    def test_malformed_steps_and_model_schema(self):
        model = GeminiModel('gemini-test', 'key')
        malformed = [
            (gemini(dict(self.valid, status=[])), 'invalid_schema'),
            (gemini(dict(self.valid, citations=[{}])), 'invalid_schema'),
            (json.dumps({'status': 'completed', 'steps': [None]}).encode(), 'invalid_response'),
            (json.dumps({'status': 'completed', 'steps': [{'type': 'function_call'}]}).encode(), 'invalid_response'),
            (json.dumps({'status': 'completed', 'steps': [{'type': 'model_output', 'content':
                          [{'type': 'thought', 'text': 'hidden'}]}]}).encode(), 'invalid_response'),
            (b'{invalid json', 'invalid_response'),
        ]
        for response, code in malformed:
            with self.subTest(code=code, response=response[:60]), patch.object(model._opener, 'open', return_value=Response(response)):
                with self.assertRaises(ModelError) as caught:
                    model.answer('Question?', self.evidence)
                self.assertEqual(caught.exception.code, code)

    def test_thought_step_before_output_and_split_text(self):
        model = GeminiModel('gemini-test', 'key')
        content = json.dumps(self.valid)
        response = {'status': 'completed', 'steps': [{'type': 'thought', 'signature': 'opaque'},
                    {'type': 'model_output', 'content': [{'type': 'text', 'text': content[:10]},
                                                          {'type': 'text', 'text': content[10:]}]}]}
        with patch.object(model._opener, 'open', return_value=Response(json.dumps(response).encode())):
            self.assertEqual(model.answer('Question?', self.evidence), self.valid)

    def test_local_endpoint_restrictions_and_payload(self):
        for url in ['http://localhost:11434', 'http://127.0.0.2:11434', 'http://127.0.0.1:11434/evil',
                    'http://127.0.0.1@evil.test', 'https://127.0.0.1', 'http://127.0.0.1:0']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                LocalModel('model', url)
        model = LocalModel('test')
        outer = {'done': True, 'done_reason': 'stop', 'message': {'role': 'assistant', 'content': json.dumps(self.valid)}}
        with patch.object(model._opener, 'open', return_value=Response(json.dumps(outer).encode())) as opened:
            self.assertEqual(model.answer('Question?', self.evidence), self.valid)
        self.assertEqual(opened.call_args.args[0].full_url, 'http://127.0.0.1:11434/api/chat')
        self.assertFalse(json.loads(opened.call_args.args[0].data)['stream'])
        outer['done_reason'] = 'length'
        with patch.object(model._opener, 'open', return_value=Response(json.dumps(outer).encode())):
            with self.assertRaises(ModelError):
                model.answer('Question?', self.evidence)

    def test_no_evidence_answer_is_valid_only_if_insufficient(self):
        model = GeminiModel('gemini-test', 'key')
        insufficient = {'status': 'insufficient_evidence', 'answer': 'Ask HR.', 'citations': []}
        with patch.object(model._opener, 'open', return_value=Response(gemini(insufficient))):
            self.assertEqual(model.answer('Question?', []), insufficient)


if __name__ == '__main__':
    unittest.main()
