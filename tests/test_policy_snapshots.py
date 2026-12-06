import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
import unittest

from core.policy_import import preview_documents
from core.policy_snapshots import SnapshotStore


def sample(text):
    return preview_documents([{'name': 'handbook.md', 'content': '# Fictional policy\n' + text}], '2026 fictional')


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.workspace = Path(self.tmp.name) / 'isolated'

    def test_publish_reopen_and_rollback_keep_immutable_content(self):
        first, second = sample('First version.'), sample('Second version.')
        with SnapshotStore(self.workspace) as store:
            self.assertIsNone(store.active())
            one = store.publish(first, first['review_digest'])
            two = store.publish(second, second['review_digest'])
            self.assertNotEqual(one['id'], two['id'])
            self.assertEqual(store.active(), two)
            self.assertEqual(store.get_policies(one['id']), first['policies'])
            self.assertEqual(store.activate(one['id']), one)
        with SnapshotStore(self.workspace) as store:
            self.assertEqual(store.active(), one)
            self.assertEqual(len(store.list_snapshots()), 2)
            self.assertEqual(store.get_policies(two['id']), second['policies'])
        self.assertEqual({p.name for p in self.workspace.iterdir()}, {'policy-snapshots.sqlite3'})

    def test_publish_preview_with_slug_truncated_after_hyphen(self):
        review = preview_documents([{'name': 'a' * 59 + ' b.md', 'content': '# Policy\nFictional text.'}], 'v1')
        self.assertIn('--1', review['policies'][0]['id'])
        with SnapshotStore(self.workspace) as store:
            meta = store.publish(review, review['review_digest'])
            self.assertEqual(store.get_policies(meta['id']), review['policies'])

    def test_changed_or_invalid_preview_never_changes_active_snapshot(self):
        review = sample('A fictional allowance.')
        with SnapshotStore(self.workspace) as store:
            original = store.publish(review, review['review_digest'])
            review['policies'][0]['text'] = 'Changed after review.'
            with self.assertRaises(ValueError):
                store.publish(review, review['review_digest'])
            for invalid in ['../escape', '', '0' * 64, None]:
                with self.subTest(value=invalid), self.assertRaises(ValueError):
                    store.activate(invalid)
            self.assertEqual(store.active(), original)
            self.assertEqual(len(store.list_snapshots()), 1)
            malformed = sample('Synthetic text.')
            malformed['policies'][0]['title'] = '\ud800'
            with self.assertRaises(ValueError):
                store.publish(malformed, malformed['review_digest'])

    def test_corruption_cannot_be_read_or_activated_and_keeps_previous_pointer(self):
        first, second = sample('First.'), sample('Second.')
        with SnapshotStore(self.workspace) as store:
            one = store.publish(first, first['review_digest'])
            two = store.publish(second, second['review_digest'])
            store._connection.execute('UPDATE policy_snapshots SET policies_json = ? WHERE id = ?', ('[]', one['id']))
            store._connection.commit()
            with self.assertRaises(ValueError):
                store.get_policies(one['id'])
            with self.assertRaises(ValueError):
                store.activate(one['id'])
            self.assertEqual(store.active(), two)

    def test_concurrent_publishes_preserve_both_and_one_complete_active_snapshot(self):
        one, two = sample('One.'), sample('Two.')
        with SnapshotStore(self.workspace):
            pass
        barrier = Barrier(2)
        def publish(review):
            with SnapshotStore(self.workspace) as store:
                barrier.wait(timeout=10)
                return store.publish(review, review['review_digest'])
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(publish, [one, two]))
        with SnapshotStore(self.workspace) as store:
            self.assertEqual({x['id'] for x in outcomes}, {one['review_digest'], two['review_digest']})
            self.assertEqual(len(store.list_snapshots()), 2)
            self.assertIn(store.active()['id'], {x['id'] for x in outcomes})
            self.assertEqual(len(store.get_policies(store.active()['id'])), 1)

    def test_concurrent_publish_and_rollback_leave_a_complete_active_snapshot(self):
        one, two = sample('First.'), sample('Second.')
        with SnapshotStore(self.workspace) as store:
            first = store.publish(one, one['review_digest'])
        barrier = Barrier(2)
        def publish_or_rollback(which):
            with SnapshotStore(self.workspace) as store:
                barrier.wait(timeout=10)
                return (store.publish(two, two['review_digest']) if which == 'publish'
                        else store.activate(first['id']))
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(publish_or_rollback, ['publish', 'rollback']))
        with SnapshotStore(self.workspace) as store:
            self.assertEqual({r['id'] for r in results}, {first['id'], two['review_digest']})
            self.assertIn(store.active()['id'], {first['id'], two['review_digest']})
            self.assertEqual(len(store.get_policies(store.active()['id'])), 1)


if __name__ == '__main__':
    unittest.main()
