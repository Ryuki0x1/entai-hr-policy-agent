import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent


class CliTests(unittest.TestCase):
    def test_rejected_commands_do_not_create_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'new' / 'test.db'
            for args in [('ticket', '--employee', 'SYN001', '--summary', 'Review travel'),
                         ('ask', ' '), ('ask', 'x' * 2001), ('ask', 'ß' * 1001)]:
                result = subprocess.run([sys.executable, '-m', 'core', '--db', str(path), *args],
                                        cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(path.parent.exists())

    def test_confirmed_ticket_persists_across_index_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'demo.db'
            command = [sys.executable, '-m', 'core', '--db', str(path)]
            result = subprocess.run(command + ['ticket', '--employee', 'SYN001',
                                    '--summary', 'Review travel', '--approve'],
                                    cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], 'pending_review')
            result = subprocess.run(command + ['ask', 'annual leave'],
                                    cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            from core.storage import Store
            with Store(path) as store:
                self.assertEqual(store.ticket_count(), 1)
