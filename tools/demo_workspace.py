"""Create a fresh, isolated fictional entAI workspace without erasing old data.

Run ``python -m tools.demo_workspace`` from the project root. Each invocation
creates a new directory in the OS temporary area and prints a PowerShell
command for starting the UI using it. It does not start the server itself.
"""

from pathlib import Path
import sys
import tempfile

from core.domains import catalog, load_policies
from core.hr_requests import HRRequestStore
from core.policy_snapshots import SnapshotStore
from core.storage import Store


def create_workspace(parent=None):
    """Seed a new unique demo directory; never overwrite an existing database."""
    directory = Path(tempfile.mkdtemp(prefix='entai-demo-', dir=parent)).resolve()
    hr_db = directory / 'hr_demo.db'
    for domain in catalog():
        db = hr_db if domain == 'hr' else directory / f'hr_demo_{domain}.db'
        with Store(db) as store:
            store.index_policies(load_policies(domain))
    with HRRequestStore(hr_db):
        pass
    snapshots = directory / 'fictional-snapshots'
    with SnapshotStore(snapshots):
        pass
    return {'directory': str(directory), 'hr_database': str(hr_db),
            'snapshot_workspace': str(snapshots)}


def _ps_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def main():
    workspace = create_workspace()
    start_command = (
        f"& {_ps_quote(sys.executable)} -m core.web --db {_ps_quote(workspace['hr_database'])} "
        f"--snapshot-workspace {_ps_quote(workspace['snapshot_workspace'])}"
    )
    print(f"New fictional workspace: {workspace['directory']}")
    print('Previous workspaces are not modified. Run this command from the project root:')
    print(start_command)
    print('Stop any existing server on port 8765 first, or add --port 8766 to the command.')


if __name__ == '__main__':
    main()
