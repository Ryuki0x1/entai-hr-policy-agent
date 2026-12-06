"""Isolated, fictional policy snapshots; never modifies the active HR index.

The workspace directory is selected by trusted local code. It is not an
authentication, tenant isolation, or real-customer storage boundary.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3

from core.policy_import import MAX_DOCUMENT_BYTES, MAX_FILES, MAX_SECTIONS, _digest


_ID = re.compile(r'^[0-9a-f]{64}$')
_FIELDS = {'id', 'title', 'text', 'source', 'version'}


def _validated_policies(review, digest):
    if (not isinstance(review, dict) or review.get('synthetic_only') is not True
            or not isinstance(review.get('policies'), list)
            or not 1 <= len(review['policies']) <= MAX_SECTIONS
            or not isinstance(digest, str) or not _ID.fullmatch(digest)):
        raise ValueError('A reviewed fictional preview and valid digest are required.')
    policies = review['policies']
    seen = set()
    total = 0
    for p in policies:
        if (not isinstance(p, dict) or set(p) != _FIELDS or
                any(not isinstance(p[k], str) or not p[k].strip() for k in _FIELDS)):
            raise ValueError('Each section must contain the expected nonempty text fields.')
        if len(p['id']) > 100 or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', p['id']):
            raise ValueError('Invalid section ID.')
        if p['id'] in seen or len(p['title']) > 200 or len(p['version']) > 100 or len(p['source']) > 250:
            raise ValueError('Duplicate ID or oversized metadata.')
        seen.add(p['id'])
        try:
            total += len(p['text'].encode('utf-8'))
        except UnicodeEncodeError:
            raise ValueError('Sections must be valid UTF-8.') from None
    if total > MAX_FILES * MAX_DOCUMENT_BYTES:
        raise ValueError('Snapshot exceeds the document size limit.')
    try:
        actual = _digest(policies)
    except (ValueError, UnicodeEncodeError, RecursionError):
        raise ValueError('Invalid preview content.') from None
    if digest != review.get('review_digest') or digest != actual:
        raise ValueError('Preview changed since review.')
    # Round trip creates an independent copy rather than trusting mutable input.
    return json.loads(json.dumps(policies, ensure_ascii=False))


class SnapshotStore:
    """Transactional local history; concurrent successful writes use last-commit wins."""

    def __init__(self, workspace_directory):
        workspace = Path(workspace_directory)
        workspace.mkdir(parents=True, exist_ok=True)
        path = workspace / 'policy-snapshots.sqlite3'
        if path.is_symlink():
            raise ValueError('Snapshot database cannot be a symbolic link.')
        self._connection = sqlite3.connect(str(path), timeout=10)
        self._connection.row_factory = sqlite3.Row
        try:
            self._connection.executescript('''
                CREATE TABLE IF NOT EXISTS policy_snapshots (
                    id TEXT PRIMARY KEY, created_at TEXT NOT NULL,
                    section_count INTEGER NOT NULL, policies_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS policy_snapshot_active (
                    singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
                    snapshot_id TEXT NOT NULL REFERENCES policy_snapshots(id)
                );
            ''')
        except Exception:
            self._connection.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def close(self):
        self._connection.close()

    @staticmethod
    def _valid_id(snapshot_id):
        if not isinstance(snapshot_id, str) or not _ID.fullmatch(snapshot_id):
            raise ValueError('Invalid snapshot ID.')

    def publish(self, review, confirmed_digest):
        policies = _validated_policies(review, confirmed_digest)
        payload = json.dumps(policies, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        created_at = datetime.now(timezone.utc).isoformat()
        with self._connection:
            self._connection.execute(
                'INSERT OR IGNORE INTO policy_snapshots (id, created_at, section_count, policies_json) VALUES (?, ?, ?, ?)',
                (confirmed_digest, created_at, len(policies), payload))
            stored = self._connection.execute('SELECT policies_json FROM policy_snapshots WHERE id = ?',
                                              (confirmed_digest,)).fetchone()
            if stored['policies_json'] != payload:
                raise ValueError('Existing snapshot content is inconsistent.')
            self._connection.execute(
                'INSERT INTO policy_snapshot_active (singleton, snapshot_id) VALUES (1, ?) '
                'ON CONFLICT(singleton) DO UPDATE SET snapshot_id = excluded.snapshot_id',
                (confirmed_digest,))
        return self._metadata(confirmed_digest)

    def _metadata(self, snapshot_id):
        row = self._connection.execute(
            'SELECT id, created_at, section_count FROM policy_snapshots WHERE id = ?', (snapshot_id,)).fetchone()
        return dict(row) if row else None

    def list_snapshots(self):
        rows = self._connection.execute(
            'SELECT id, created_at, section_count FROM policy_snapshots ORDER BY created_at DESC, id').fetchall()
        return [dict(row) for row in rows]

    def active(self):
        row = self._connection.execute('''SELECT s.id, s.created_at, s.section_count
            FROM policy_snapshots AS s JOIN policy_snapshot_active AS a ON a.snapshot_id = s.id
            WHERE a.singleton = 1''').fetchone()
        return dict(row) if row else None

    def activate(self, snapshot_id):
        self._valid_id(snapshot_id)
        try:
            self._connection.execute('BEGIN IMMEDIATE')
            self.get_policies(snapshot_id)
            self._connection.execute(
                'INSERT INTO policy_snapshot_active (singleton, snapshot_id) VALUES (1, ?) '
                'ON CONFLICT(singleton) DO UPDATE SET snapshot_id = excluded.snapshot_id', (snapshot_id,))
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise
        return self._metadata(snapshot_id)

    def get_policies(self, snapshot_id):
        self._valid_id(snapshot_id)
        row = self._connection.execute('SELECT policies_json FROM policy_snapshots WHERE id = ?', (snapshot_id,)).fetchone()
        if not row:
            raise ValueError('Snapshot does not exist.')
        try:
            policies = json.loads(row['policies_json'])
            if _digest(policies) != snapshot_id:
                raise ValueError('Snapshot content failed integrity verification.')
            return policies
        except (ValueError, TypeError, RecursionError, UnicodeEncodeError):
            raise ValueError('Snapshot content failed integrity verification.') from None
