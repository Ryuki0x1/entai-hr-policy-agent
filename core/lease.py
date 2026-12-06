"""Exclusive OS-held lease for development servers sharing a database."""
from pathlib import Path
import os


class DatabaseLease:
    def __init__(self, path):
        self.path = Path(str(Path(path).resolve()) + '.server.lock')

    def __enter__(self):
        self.file = self.path.open('a+b')
        try:
            self.file.seek(0, 2)
            if not self.file.tell():
                self.file.write(b'0')
                self.file.flush()
            self.file.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.file.close()
            raise ValueError('Another entAI server is using this database. Choose a different --db.') from None
        return self

    def __exit__(self, *args):
        self.file.close()  # OS releases lock even if the process exits.
