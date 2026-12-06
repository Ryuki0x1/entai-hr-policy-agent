import http.client
import json
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
from threading import Thread
import unittest

from core.runtime import load_hr_policies
from core.storage import Store
from core.web import make_server
from core.domains import load_policies


class WebTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'test.db'
        with Store(self.path) as store:
            store.index_policies(load_hr_policies())
        it_path = Path(self.tmp.name) / 'it.db'
        with Store(it_path) as store:
            store.index_policies(load_policies('it'))
        self.snapshot_workspace = Path(self.tmp.name) / 'fictional-workspace'
        self.server = make_server(self.path, port=0, domain_paths={'hr': self.path, 'it': it_path},
                                  snapshot_workspace=self.snapshot_workspace)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.tmp.cleanup()

    def request(self, method, path, payload=None, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            connection.request(method, path, body=json.dumps(payload) if payload is not None else None,
                               headers=headers or {})
            response = connection.getresponse()
            return response.status, dict(response.headers), response.read()
        finally:
            connection.close()

    def test_assets_and_secret_paths(self):
        status, headers, body = self.request('GET', '/')
        self.assertEqual(status, 200)
        self.assertIn(b'entAI', body)
        self.assertIn("default-src 'self'", headers['Content-Security-Policy'])
        for path in ['/.env', '/core/config.py', '/../../.env', '/api/ticket']:
            self.assertEqual(self.request('GET', path)[0], 404)

    def test_read_only_api(self):
        headers = {'Content-Type': 'application/json'}
        status, _, body = self.request('POST', '/api/ask', {'question': 'annual leave', 'mode': 'baseline'}, headers)
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)['evidence'])
        status, _, body = self.request('POST', '/api/ask', {'question': 'annual leave', 'mode': 'model'}, headers)
        self.assertEqual(json.loads(body)['status'], 'model_unavailable')
        self.assertEqual(self.request('POST', '/api/ticket', {}, headers)[0], 404)
        with Store(self.path) as store:
            self.assertEqual(store.ticket_count(), 0)

    def test_origin_host_and_input_rejection(self):
        self.assertEqual(self.request('GET', '/', headers={'Host': 'attacker.example'})[0], 403)
        self.assertEqual(self.request('POST', '/api/ask', {},
                                     {'Origin': 'https://attacker.example', 'Content-Type': 'application/json'})[0], 403)
        self.assertEqual(self.request('POST', '/api/ask', [], {'Content-Type': 'application/json'})[0], 400)
        self.assertEqual(self.request('POST', '/api/ask', {})[0], 415)

    def test_domain_discovery_and_isolation(self):
        status, _, body = self.request('GET', '/api/domains')
        self.assertEqual(status, 200)
        self.assertEqual({d['id'] for d in json.loads(body)['domains']}, {'hr', 'it'})
        headers = {'Content-Type': 'application/json'}
        for domain, expected in [('it', True), ('hr', False)]:
            status, _, body = self.request('POST', '/api/ask',
                {'question': 'password reset', 'mode': 'baseline', 'domain': domain}, headers)
            self.assertEqual(status, 200)
            self.assertEqual(bool(json.loads(body)['evidence']), expected)
        self.assertEqual(self.request('POST', '/api/ask',
            {'question': 'test', 'mode': 'baseline', 'domain': '../hr'}, headers)[0], 400)

    def test_fictional_company_matches_accepted_demo_identities(self):
        status, _, body = self.request('GET', '/api/demo-company')
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertTrue(data['company']['fictional'])
        self.assertEqual({e['employee_id'] for e in data['employees']}, {'SYN001', 'SYN002'})
        self.assertTrue(all('annual_leave_balance_days' not in e for e in data['employees']))

    def test_hr_review_flow_requires_origin_token_and_is_idempotent(self):
        status, _, body = self.request('GET', '/api/hr/session')
        self.assertEqual(status, 200)
        token = json.loads(body)['token']
        origin = f'http://127.0.0.1:{self.server.server_port}'
        headers = {'Content-Type': 'application/json', 'Origin': origin, 'X-Entai-Token': token}
        payload = {'employee_id': 'SYN001', 'summary': 'Review sample leave request'}
        self.assertEqual(self.request('POST', '/api/hr/propose', payload,
                         {'Content-Type': 'application/json', 'Origin': origin})[0], 403)
        self.assertEqual(self.request('POST', '/api/hr/propose', payload,
                         {'Content-Type': 'application/json', 'Origin': 'https://attacker.example',
                          'X-Entai-Token': token})[0], 403)
        self.assertEqual(self.request('POST', '/api/hr/propose', payload,
                         {'Content-Type': 'application/json', 'Origin': origin,
                          'X-Entai-Token': 'stale-token'})[0], 403)
        self.assertEqual(self.request('POST', '/api/hr/propose',
                         {'employee_id': 'SYN999', 'summary': 'Request'}, headers)[0], 400)
        status, _, body = self.request('POST', '/api/hr/propose', payload, headers)
        self.assertEqual(status, 200)
        proposal = json.loads(body)
        self.assertEqual(json.loads(self.request('GET', '/api/hr/requests')[2])['requests'], [])
        self.assertEqual(self.request('POST', '/api/hr/confirm',
                         {'id': proposal['id'], 'digest': '0' * 64}, headers)[0], 400)
        confirm = {'id': proposal['id'], 'digest': proposal['digest']}
        first = self.request('POST', '/api/hr/confirm', confirm, headers)
        second = self.request('POST', '/api/hr/confirm', confirm, headers)
        self.assertEqual(first[0], 200)
        self.assertEqual(json.loads(first[2]), json.loads(second[2]))
        self.assertEqual(len(json.loads(self.request('GET', '/api/hr/requests')[2])['requests']), 1)

    def test_import_preview_and_download_bind_review_without_changing_index(self):
        token = json.loads(self.request('GET', '/api/hr/session')[2])['token']
        origin = f'http://127.0.0.1:{self.server.server_port}'
        headers = {'Content-Type': 'application/json', 'Origin': origin, 'X-Entai-Token': token}
        payload = {'synthetic': True, 'filename': 'fictional.md', 'version': 'sample-v1',
                   'content': '# Training\nFictional training allowance is 300 units.\n'}
        self.assertEqual(self.request('POST', '/api/import/preview', payload,
                         {'Content-Type': 'application/json', 'Origin': origin})[0], 403)
        self.assertEqual(self.request('POST', '/api/import/preview', payload,
                         {**headers, 'Origin': 'https://attacker.example'})[0], 403)
        status, _, body = self.request('POST', '/api/import/preview', payload, headers)
        self.assertEqual(status, 200)
        review = json.loads(body)
        self.assertTrue(review['synthetic_only'])
        self.assertEqual(review['policies'][0]['source'], 'fictional.md#L1-L2')
        download = {**payload, 'digest': review['review_digest']}
        self.assertEqual(self.request('POST', '/api/import/download',
                         {**download, 'content': '# Changed\nOther text.'}, headers)[0], 400)
        self.assertEqual(self.request('POST', '/api/import/download',
                         {**download, 'digest': '0' * 64}, headers)[0], 400)
        status, response_headers, body = self.request('POST', '/api/import/download', download, headers)
        self.assertEqual(status, 200)
        self.assertIn('attachment', response_headers['Content-Disposition'])
        self.assertEqual(json.loads(body), review['policies'])
        with Store(self.path) as store:
            self.assertFalse(store.search('training'))
            self.assertTrue(store.search('annual leave'))
            self.assertEqual(store.ticket_count(), 0)

    def test_import_rejects_invalid_documents_and_body_limits(self):
        token = json.loads(self.request('GET', '/api/hr/session')[2])['token']
        headers = {'Content-Type': 'application/json',
                   'Origin': f'http://127.0.0.1:{self.server.server_port}', 'X-Entai-Token': token}
        payload = {'synthetic': True, 'filename': 'fictional.md', 'version': 'v1', 'content': 'text'}
        for changed in [{'synthetic': False}, {'synthetic': 1}, {'filename': '../secret.md'},
                        {'filename': 'C:\\secret.md'}, {'filename': 'sample.pdf'}, {'content': ''},
                        {'content': 'x' * 256001}, {'version': ''}]:
            with self.subTest(changed=list(changed)):
                self.assertEqual(self.request('POST', '/api/import/preview', {**payload, **changed}, headers)[0], 400)
        # Send just headers: the server rejects the declared oversized body before reading it.
        # Sending megabytes concurrently with an early 413 can reset Windows sockets.
        oversized = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            oversized.putrequest('POST', '/api/import/preview')
            for name, value in headers.items():
                oversized.putheader(name, value)
            oversized.putheader('Content-Length', '1600001')
            oversized.endheaders()
            response = oversized.getresponse()
            self.assertEqual(response.status, 413)
            response.read()
        finally:
            oversized.close()

        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            connection.request('POST', '/api/import/preview',
                               body='{"synthetic":true,"synthetic":true,"filename":"a.md","version":"v1","content":"x"}',
                               headers=headers)
            response = connection.getresponse()
            self.assertEqual(response.status, 400)
            response.read()
        finally:
            connection.close()

    def test_snapshot_review_publish_query_rollback_and_restart(self):
        token = json.loads(self.request('GET', '/api/hr/session')[2])['token']
        origin = f'http://127.0.0.1:{self.server.server_port}'
        headers = {'Content-Type': 'application/json', 'Origin': origin, 'X-Entai-Token': token}
        self.assertEqual(json.loads(self.request('GET', '/api/snapshots')[2]),
                         {'enabled': True, 'active': None, 'snapshots': [],
                          'damaged_count': 0, 'active_unavailable': False})
        def publish(amount):
            payload = {'synthetic': True, 'filename': 'training.md', 'version': f'v{amount}',
                       'content': f'# Learning allowance\nFictional learning allowance is {amount} units.'}
            review = json.loads(self.request('POST', '/api/import/preview', payload, headers)[2])
            body = {**payload, 'digest': review['review_digest']}
            self.assertEqual(self.request('POST', '/api/snapshots/publish', body,
                                         {'Content-Type': 'application/json', 'Origin': origin})[0], 403)
            self.assertEqual(self.request('POST', '/api/snapshots/publish',
                                          {**body, 'content': 'Changed after preview.'}, headers)[0], 400)
            status, _, response = self.request('POST', '/api/snapshots/publish', body, headers)
            self.assertEqual(status, 200)
            return json.loads(response)
        first, second = publish(300), publish(400)
        listing = json.loads(self.request('GET', '/api/snapshots')[2])
        self.assertEqual(listing['active']['id'], second['id'])
        self.assertEqual(listing['active']['versions'], ['v400'])
        self.assertEqual({tuple(item['versions']) for item in listing['snapshots']}, {('v300',), ('v400',)})
        self.assertEqual(len(listing['snapshots']), 2)
        self.assertEqual(self.request('POST', '/api/snapshots/activate',
                                      {'snapshot_id': '../escape'}, headers)[0], 400)
        self.assertEqual(self.request('POST', '/api/snapshots/activate',
                                      {'snapshot_id': first['id']}, headers)[0], 200)
        status, _, response = self.request('POST', '/api/snapshots/ask',
                                           {'snapshot_id': first['id'], 'question': 'learning allowance'}, headers)
        self.assertEqual(status, 200)
        result = json.loads(response)
        self.assertEqual(result['snapshot_id'], first['id'])
        self.assertTrue(any('300 units' in item['text'] for item in result['evidence']))
        with Store(self.path) as store:
            self.assertFalse(store.search('learning'))
            self.assertTrue(store.search('annual leave'))
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.server = make_server(self.path, port=0, snapshot_workspace=self.snapshot_workspace)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.assertEqual(json.loads(self.request('GET', '/api/snapshots')[2])['active']['id'], first['id'])
        # Tampered stored content is never surfaced as trusted metadata.
        with closing(sqlite3.connect(self.snapshot_workspace / 'policy-snapshots.sqlite3')) as db:
            with db:
                db.execute('UPDATE policy_snapshots SET policies_json = ? WHERE id = ?', ('[]', first['id']))
        status, _, body = self.request('GET', '/api/snapshots')
        self.assertEqual(status, 200)
        damaged_listing = json.loads(body)
        self.assertEqual(damaged_listing['damaged_count'], 1)
        self.assertTrue(damaged_listing['active_unavailable'])
        self.assertIsNone(damaged_listing['active'])
        self.assertEqual([item['id'] for item in damaged_listing['snapshots']], [second['id']])
        self.assertNotIn('policies_json', body.decode())
        # Restart changed the session token. A healthy snapshot is still recoverable.
        token = json.loads(self.request('GET', '/api/hr/session')[2])['token']
        headers = {'Content-Type': 'application/json',
                   'Origin': f'http://127.0.0.1:{self.server.server_port}', 'X-Entai-Token': token}
        self.assertEqual(self.request('POST', '/api/snapshots/activate',
                                      {'snapshot_id': second['id']}, headers)[0], 200)
        listing = json.loads(self.request('GET', '/api/snapshots')[2])
        self.assertEqual(listing['active']['id'], second['id'])
        self.assertFalse(listing['active_unavailable'])
        self.assertEqual(listing['damaged_count'], 1)

    def test_snapshot_workspace_disabled_and_database_collision(self):
        disabled = make_server(self.path, port=0)
        thread = Thread(target=disabled.serve_forever, daemon=True)
        thread.start()
        connection = http.client.HTTPConnection('127.0.0.1', disabled.server_port, timeout=5)
        try:
            connection.request('GET', '/api/snapshots')
            response = connection.getresponse()
            self.assertEqual(json.loads(response.read()), {'enabled': False, 'active': None, 'snapshots': []})
        finally:
            connection.close()
            disabled.shutdown()
            disabled.server_close()
            thread.join()
        with self.assertRaises(ValueError):
            make_server(self.snapshot_workspace / 'policy-snapshots.sqlite3', port=0,
                        snapshot_workspace=self.snapshot_workspace)
