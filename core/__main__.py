"""Run with python -m core. Uses only synthetic local data."""

import argparse
import json
import sqlite3
from pathlib import Path

from core.runtime import PolicyAssistant, load_hr_policies, validate_question
from core.storage import Store, validate_ticket


def main() -> int:
    parser = argparse.ArgumentParser(description='Synthetic HR policy assistant foundation')
    parser.add_argument('--db', default='data/hr_demo.db', help='Local demo database path')
    commands = parser.add_subparsers(dest='command', required=True)
    ask = commands.add_parser('ask', help='Find policy evidence (no model calls or actions)')
    ask.add_argument('question')
    ticket = commands.add_parser('ticket', help='Record a synthetic request for human review')
    ticket.add_argument('--employee', required=True, choices=['SYN001', 'SYN002'])
    ticket.add_argument('--summary', required=True)
    ticket.add_argument('--approve', action='store_true', help='Confirm writing this exact demo request locally')
    args = parser.parse_args()
    try:
        if args.command == 'ask':
            validate_question(args.question)
        else:
            validate_ticket(args.employee, args.summary, args.approve)
        path = Path(args.db)
        path.parent.mkdir(parents=True, exist_ok=True)
        with Store(path) as store:
            store.index_policies(load_hr_policies())
            if args.command == 'ask':
                result = PolicyAssistant(store).ask(args.question)
            else:
                result = store.create_ticket(args.employee, args.summary, approved=args.approve)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (ValueError, PermissionError, sqlite3.Error) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())
