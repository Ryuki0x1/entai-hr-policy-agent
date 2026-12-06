"""Demonstrate fictional snapshot publication and rollback in temporary storage."""
import json
from pathlib import Path
import tempfile

from core.policy_import import preview_documents
from core.policy_snapshots import SnapshotStore
from core.runtime import PolicyAssistant
from core.storage import Store


def run():
    def version(amount):
        text = f'# Learning allowance\nFictional learning allowance is USD {amount} per year.'
        return preview_documents([{'name': 'handbook.md', 'content': text}], f'fictional-{amount}')

    with tempfile.TemporaryDirectory(prefix='entai-snapshots-') as tmp:
        root = Path(tmp)
        one, two = version(300), version(400)
        with SnapshotStore(root / 'workspace') as snapshots:
            first = snapshots.publish(one, one['review_digest'])
            second = snapshots.publish(two, two['review_digest'])
            snapshots.activate(first['id'])
        with SnapshotStore(root / 'workspace') as snapshots:
            active = snapshots.active()
            if active['id'] != first['id'] or len(snapshots.list_snapshots()) != 2:
                raise RuntimeError('Snapshot rollback did not persist.')
            policies = snapshots.get_policies(active['id'])
        with Store(root / 'derived-index.db') as index:
            index.index_policies(policies)
            result = PolicyAssistant(index).ask('What is the learning allowance?')
            evidence = next((item for item in result['evidence'] if 'USD 300' in item['text']), None)
            if not evidence or 'USD 400' in evidence['text']:
                raise RuntimeError('Retrieved evidence did not match the selected snapshot.')
        return {'published_versions': 2, 'latest_snapshot': second['id'],
                'restored_snapshot': active['id'], 'restored_source': evidence['source'],
                'restored_text': evidence['text'],
                'scope': 'Fictional isolated workspace, simulated review, no change to the running app.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
