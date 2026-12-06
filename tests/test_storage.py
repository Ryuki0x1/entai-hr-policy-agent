import sqlite3
import tempfile
import unittest
from pathlib import Path

from core.storage import Store


POLICIES = [
    {"id": "leave", "title": "Leave policy", "text": "Employees receive annual leave.",
     "source": "policies/leave.md", "version": "1"},
    {"id": "hours", "title": "Working hours", "text": "Standard working hours are flexible.",
     "source": "policies/hours.md", "version": "1"},
]


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "data.sqlite3"
        self.store = Store(self.path)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_search_and_idempotent_replacement(self):
        self.store.index_policies(POLICIES)
        self.store.index_policies(POLICIES)
        self.assertEqual(self.store.search("annual leave"), [POLICIES[0]])
        self.store.index_policies(POLICIES[1:])
        self.assertEqual(self.store.search("leave"), [])
        self.assertEqual(self.store.search("working")[0], POLICIES[1])

    def test_unsafe_fts_syntax_is_treated_as_text(self):
        self.store.index_policies(POLICIES)
        for query in ['"leave', 'title:leave', 'leave OR (((*', 'NEAR(leave, hours)', "' OR 1=1 --"]:
            with self.subTest(query=query):
                self.assertIsInstance(self.store.search(query), list)
        self.assertEqual(self.store.search('***'), [])
        with self.assertRaises(ValueError):
            self.store.search('a' * 2001)

    def test_atomic_index_replacement_on_duplicate_id(self):
        self.store.index_policies(POLICIES)
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.index_policies([POLICIES[0], POLICIES[0]])
        self.assertEqual(self.store.search('working'), [POLICIES[1]])

    def test_approval_and_validation_leave_no_writes(self):
        invalid = [
            ("SYN001", "Leave request", False), ("SYN001", "Leave request", 1),
            ("UNKNOWN", "Leave request", True), ("SYN001", "  ", True),
            ("SYN001", "x" * 501, True), ("SYN001", "hello\nworld", True),
            ("SYN001", "hello\x00world", True),
        ]
        for employee, summary, approval in invalid:
            with self.subTest(employee=employee, summary=summary, approval=approval):
                with self.assertRaises(ValueError):
                    self.store.create_ticket(employee, summary, approval)
                self.assertEqual(self.store.ticket_count(), 0)
        ticket = self.store.create_ticket("SYN001", "Request leave", True)
        self.assertEqual(ticket["status"], "pending_review")
        self.assertEqual(ticket["employee_id"], "SYN001")
        self.assertEqual(self.store.ticket_count(), 1)

    def test_persistence_and_context_manager(self):
        self.store.create_ticket("SYN002", "Update details", True)
        with Store(self.path) as other:
            self.assertEqual(other.ticket_count(), 1)
        with self.assertRaises(sqlite3.ProgrammingError):
            other.ticket_count()


if __name__ == "__main__":
    unittest.main()
