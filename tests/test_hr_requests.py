import concurrent.futures
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from core.hr_requests import HRRequestStore


class HRRequestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'hr.sqlite3'
        self.store = HRRequestStore(self.path)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_review_and_idempotent_confirmation(self):
        proposal = self.store.propose('SYN001', 'Request annual leave')
        self.assertEqual(self.store.list_requests(), [])
        for digest in ('', '0' * 64, None):
            with self.assertRaises(ValueError):
                self.store.confirm(proposal['id'], digest)
            self.assertEqual(self.store.list_requests(), [])
        request = self.store.confirm(proposal['id'], proposal['digest'])
        self.assertEqual(request['status'], 'pending_review')
        self.assertEqual(request['summary'], proposal['summary'])
        self.assertEqual(self.store.confirm(proposal['id'], proposal['digest']), request)
        with HRRequestStore(self.path) as reopened:
            self.assertEqual(reopened.list_requests(), [request])

    def test_validation_and_cross_proposal_digest(self):
        for employee, summary in [('SYN003', 'valid'), ('SYN001', ''),
                                  ('SYN001', 'x' * 501), ('SYN002', 'a\nb')]:
            with self.subTest(employee=employee, summary=summary):
                with self.assertRaises(ValueError):
                    self.store.propose(employee, summary)
        first = self.store.propose('SYN001', 'same')
        second = self.store.propose('SYN002', 'same')
        with self.assertRaises(ValueError):
            self.store.confirm(first['id'], second['digest'])
        with self.assertRaises(ValueError):
            self.store.confirm('0' * 36, first['digest'])
        self.assertEqual(self.store.list_requests(), [])

    def test_proposals_are_immutable(self):
        proposal = self.store.propose('SYN002', 'Original')
        with closing(sqlite3.connect(self.path)) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute('UPDATE hr_proposals SET summary = ? WHERE id = ?',
                                   ('Changed', proposal['id']))
        self.assertEqual(self.store.confirm(proposal['id'], proposal['digest'])['summary'], 'Original')

    def test_concurrent_confirmation_creates_one_request(self):
        proposal = self.store.propose('SYN001', 'Concurrent review')
        def confirm(_):
            with HRRequestStore(self.path) as store:
                return store.confirm(proposal['id'], proposal['digest'])
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(confirm, range(4)))
        self.assertTrue(all(result == results[0] for result in results))
        self.assertEqual(self.store.list_requests(), [results[0]])


if __name__ == '__main__':
    unittest.main()
