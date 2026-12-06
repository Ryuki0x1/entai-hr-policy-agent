"""Local policy search and approval-gated synthetic ticket storage."""

from pathlib import Path
import re
import sqlite3
import unicodedata
from uuid import uuid4


def validate_ticket(employee_id: str, summary: str, approved: bool = False) -> None:
    if approved is not True:
        raise ValueError('explicit approval is required')
    if not isinstance(employee_id, str) or employee_id not in ('SYN001', 'SYN002'):
        raise ValueError('unknown synthetic employee')
    if (not isinstance(summary, str) or not summary.strip() or len(summary) > 500
            or any(unicodedata.category(char) == 'Cc' for char in summary)):
        raise ValueError('summary must be nonblank, at most 500 characters, and contain no control characters')


class Store:
    """Own one SQLite connection; use as a context manager to close it."""

    def __init__(self, path: str | Path):
        self._connection = sqlite3.connect(str(path))
        self._connection.row_factory = sqlite3.Row
        try:
            self._connection.executescript("""
                CREATE TABLE IF NOT EXISTS policies (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, text TEXT NOT NULL,
                    source TEXT NOT NULL, version TEXT NOT NULL
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS policy_search USING fts5(
                    id UNINDEXED, title, text
                );
                CREATE TABLE IF NOT EXISTS tickets (
                    id TEXT PRIMARY KEY, employee_id TEXT NOT NULL,
                    summary TEXT NOT NULL, status TEXT NOT NULL
                );
            """)
        except Exception:
            self._connection.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def close(self):
        self._connection.close()

    def index_policies(self, policies: list[dict]):
        fields = ("id", "title", "text", "source", "version")
        if not isinstance(policies, list):
            raise ValueError("policies must be a list")
        rows = []
        for policy in policies:
            if not isinstance(policy, dict) or any(
                not isinstance(policy.get(field), str) for field in fields
            ):
                raise ValueError("each policy must contain string id, title, text, source and version")
            rows.append(tuple(policy[field] for field in fields))
        with self._connection:
            self._connection.execute("DELETE FROM policy_search")
            self._connection.execute("DELETE FROM policies")
            self._connection.executemany(
                "INSERT INTO policies (id, title, text, source, version) VALUES (?, ?, ?, ?, ?)", rows
            )
            self._connection.executemany(
                "INSERT INTO policy_search (id, title, text) VALUES (?, ?, ?)",
                [(row[0], row[1], row[2]) for row in rows],
            )

    def search(self, query: str, limit: int = 3) -> list[dict]:
        if not isinstance(query, str) or len(query) > 2000:
            raise ValueError("query must be a string of at most 2000 characters")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("limit must be an integer from 1 to 100")
        # Every user token is quoted. Operators, punctuation and column filters
        # therefore cannot become FTS query syntax.
        tokens = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
        if not tokens:
            return []
        match = " OR ".join('"' + token.replace('"', '""') + '"' for token in tokens)
        rows = self._connection.execute(
            """SELECT p.id, p.title, p.text, p.source, p.version
               FROM policy_search AS s JOIN policies AS p ON p.id = s.id
               WHERE policy_search MATCH ? ORDER BY bm25(policy_search), p.id LIMIT ?""",
            (match, limit),
        ).fetchall()
        return [dict(row) for row in rows]

    def create_ticket(self, employee_id: str, summary: str, approved: bool = False) -> dict:
        validate_ticket(employee_id, summary, approved)
        ticket = {"id": str(uuid4()), "employee_id": employee_id,
                  "summary": summary, "status": "pending_review"}
        with self._connection:
            self._connection.execute(
                "INSERT INTO tickets (id, employee_id, summary, status) VALUES (?, ?, ?, ?)",
                (ticket["id"], ticket["employee_id"], ticket["summary"], ticket["status"]),
            )
        return ticket

    def ticket_count(self) -> int:
        return self._connection.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
