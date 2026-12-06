import tempfile
import unittest
from pathlib import Path
import http.client
import json
from threading import Thread

from core.hr_requests import HRRequestStore
from core.policy_snapshots import SnapshotStore
from core.storage import Store
from core.web import make_server
from tools.demo_workspace import _ps_quote, create_workspace


class DemoWorkspaceTests(unittest.TestCase):
    def test_repeated_clean_workspaces_keep_prior_requests_and_seed_policies(self):
        with tempfile.TemporaryDirectory() as parent:
            first = create_workspace(parent)
            first_db = Path(first['hr_database'])
            with HRRequestStore(first_db) as requests:
                proposal = requests.propose('SYN001', 'Fictional review request')
                requests.confirm(proposal['id'], proposal['digest'])
            second = create_workspace(parent)
            self.assertNotEqual(first['directory'], second['directory'])
            with HRRequestStore(first_db) as requests:
                self.assertEqual(len(requests.list_requests()), 1)
            with HRRequestStore(second['hr_database']) as requests:
                self.assertEqual(requests.list_requests(), [])
            with Store(second['hr_database']) as store:
                self.assertTrue(store.search('annual leave'))
            with Store(Path(second['directory']) / 'hr_demo_it.db') as store:
                self.assertTrue(store.search('password reset'))
            with SnapshotStore(second['snapshot_workspace']) as snapshots:
                self.assertEqual(snapshots.list_snapshots(), [])

    def test_powershell_quote_escapes_apostrophes(self):
        self.assertEqual(_ps_quote("C:/demo's folder"), "'C:/demo''s folder'")

    def test_fresh_workspace_is_usable_via_local_ui_api(self):
        with tempfile.TemporaryDirectory() as parent:
            workspace = create_workspace(parent)
            hr = Path(workspace['hr_database'])
            it = Path(workspace['directory']) / 'hr_demo_it.db'
            server = make_server(hr, port=0, model=None,
                                 domain_paths={'hr': hr, 'it': it},
                                 snapshot_workspace=workspace['snapshot_workspace'])
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
            try:
                connection.request('POST', '/api/ask', body=json.dumps(
                    {'question': 'What is the annual leave allowance?', 'mode': 'baseline', 'domain': 'hr'}),
                    headers={'Content-Type': 'application/json'})
                response = connection.getresponse()
                payload = json.loads(response.read())
                self.assertEqual(response.status, 200)
                self.assertIn('annual-leave', [p['id'] for p in payload['evidence']])
                connection.request('GET', '/api/hr/requests')
                response = connection.getresponse()
                self.assertEqual(json.loads(response.read())['requests'], [])
            finally:
                connection.close()
                server.shutdown()
                server.server_close()
                thread.join()


if __name__ == '__main__':
    unittest.main()
