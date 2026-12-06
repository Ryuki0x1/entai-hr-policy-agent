"""Local, review-gated synthetic HR requests; no external actions are performed."""
import hashlib
import hmac
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from core.storage import validate_ticket


def _digest(proposal_id: str, employee_id: str, summary: str) -> str:
    payload = json.dumps(
        ["hr-request-v1", proposal_id, employee_id, summary],
        ensure_ascii=False, separators=(',', ':'),
    ).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()


class HRRequestStore:
    """Store immutable proposals and confirmed requests in a local SQLite database.

    The digest identifies the exact content being confirmed; it is not a login
    credential or an authorization boundary for a multi-user deployment.
    """

    def __init__(self, path: str | Path):
        self._connection = sqlite3.connect(str(path), timeout=10)
        self._connection.row_factory = sqlite3.Row
        try:
            self._connection.execute('PRAGMA foreign_keys = ON')
            self._connection.executescript('''
                CREATE TABLE IF NOT EXISTS hr_proposals (
                    id TEXT PRIMARY KEY, employee_id TEXT NOT NULL,
                    summary TEXT NOT NULL, digest TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS hr_proposals_immutable
                BEFORE UPDATE ON hr_proposals BEGIN
                    SELECT RAISE(ABORT, 'proposals are immutable');
                END;
                CREATE TABLE IF NOT EXISTS hr_requests (
                    id TEXT PRIMARY KEY, proposal_id TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL CHECK(status = 'pending_review'),
                    FOREIGN KEY (proposal_id) REFERENCES hr_proposals(id)
                );
            ''')
        except Exception:
            self._connection.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def close(self):
        self._connection.close()

    def propose(self, employee_id: str, summary: str) -> dict:
        validate_ticket(employee_id, summary, True)
        proposal_id = str(uuid4())
        digest = _digest(proposal_id, employee_id, summary)
        with self._connection:
            self._connection.execute(
                'INSERT INTO hr_proposals (id, employee_id, summary, digest) VALUES (?, ?, ?, ?)',
                (proposal_id, employee_id, summary, digest),
            )
        return {'id': proposal_id, 'employee_id': employee_id,
                'summary': summary, 'digest': digest}

    def confirm(self, proposal_id: str, digest: str) -> dict:
        if not isinstance(proposal_id, str) or not isinstance(digest, str):
            raise ValueError('proposal ID and review digest are required')
        if len(proposal_id) != 36 or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('invalid proposal ID or review digest')
        try:
            self._connection.execute('BEGIN IMMEDIATE')
            proposal = self._connection.execute(
                'SELECT id, employee_id, summary, digest FROM hr_proposals WHERE id = ?',
                (proposal_id,),
            ).fetchone()
            if proposal is None:
                raise ValueError('proposal not found')
            actual = _digest(proposal['id'], proposal['employee_id'], proposal['summary'])
            if not hmac.compare_digest(actual, proposal['digest']) or not hmac.compare_digest(actual, digest):
                raise ValueError('review digest does not match proposal')
            self._connection.execute(
                "INSERT OR IGNORE INTO hr_requests (id, proposal_id, status) VALUES (?, ?, 'pending_review')",
                (str(uuid4()), proposal_id),
            )
            row = self._connection.execute('''
                SELECT r.id, r.proposal_id, p.employee_id, p.summary, r.status
                FROM hr_requests r JOIN hr_proposals p ON p.id = r.proposal_id
                WHERE r.proposal_id = ?
            ''', (proposal_id,)).fetchone()
            self._connection.commit()
            return dict(row)
        except Exception:
            self._connection.rollback()
            raise

    def list_requests(self) -> list[dict]:
        rows = self._connection.execute('''
            SELECT r.id, r.proposal_id, p.employee_id, p.summary, r.status
            FROM hr_requests r JOIN hr_proposals p ON p.id = r.proposal_id
            ORDER BY r.rowid
        ''').fetchall()
        return [dict(row) for row in rows]
