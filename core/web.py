"""Loopback-only development UI with a reviewed synthetic request flow."""
import argparse
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import sqlite3
from pathlib import Path

from core.config import configured_model, settings
from core.runtime import ROOT, PolicyAssistant, load_hr_policies, validate_question
from core.service import AnswerService
from core.storage import Store
from core.domains import catalog, load_policies
from core.lease import DatabaseLease
from core.policy_import import preview_documents
from core.policy_snapshots import SnapshotStore


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('Duplicate JSON field.')
        obj[key] = value
    return obj

ASSETS = {'/': ('index.html', 'text/html; charset=utf-8'),
          '/vendor/daisyui.css': ('vendor/daisyui.css', 'text/css; charset=utf-8'),
          '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
          '/style.css': ('style.css', 'text/css; charset=utf-8')}


def make_server(db_path, port=8765, model=None, domain_paths=None, snapshot_workspace=None):
    service = AnswerService(db_path, model, domain_paths=domain_paths)
    if snapshot_workspace is not None:
        snapshot_db = (Path(snapshot_workspace) / 'policy-snapshots.sqlite3').resolve()
        if snapshot_db in {Path(path).resolve() for path in service.domain_paths.values()}:
            raise ValueError('Snapshot workspace must use a separate database.')
    csrf_token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(100)

        def log_message(self, format, *args):
            pass  # Questions, secrets, and provider payloads are never logged.

        def allowed(self):
            host = f'127.0.0.1:{self.server.server_port}'
            return (self.headers.get('Host') == host and
                    self.headers.get('Origin') in (None, f'http://{host}'))

        def send(self, status, body, content_type='application/json; charset=utf-8', *, download=False):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            if download:
                self.send_header('Content-Disposition', 'attachment; filename="fictional-policies.json"')
            self.send_header('Content-Security-Policy', "default-src 'self'; connect-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not self.allowed():
                return self.send(403, {'error': 'Use the local 127.0.0.1 URL.'})
            if self.path == '/api/status':
                return self.send(200, {'model': getattr(model, 'model', None)})
            if self.path == '/api/domains':
                return self.send(200, {'domains': [v for k, v in catalog().items() if k in service.domain_paths]})
            if self.path == '/api/demo-company':
                company = json.loads((ROOT / 'domains/company.json').read_text(encoding='utf-8-sig'))
                employees = json.loads((ROOT / 'domains/hr/employees.json').read_text(encoding='utf-8-sig'))
                return self.send(200, {'company': company, 'employees': [
                    {key: employee[key] for key in ('employee_id', 'name', 'department', 'role')}
                    for employee in employees]})
            if self.path == '/api/hr/session':
                return self.send(200, {'token': csrf_token})
            if self.path == '/api/snapshots':
                if snapshot_workspace is None:
                    return self.send(200, {'enabled': False, 'active': None, 'snapshots': []})
                try:
                    with SnapshotStore(snapshot_workspace) as snapshots:
                        active = snapshots.active()
                        entries = snapshots.list_snapshots()
                        valid_entries = []
                        damaged_count = 0
                        # Small demo histories only: verify each snapshot before exposing metadata.
                        for entry in entries:
                            try:
                                policies = snapshots.get_policies(entry['id'])
                                entry['versions'] = sorted({p['version'] for p in policies})
                            except (ValueError, TypeError, KeyError, UnicodeError):
                                damaged_count += 1
                                continue
                            valid_entries.append(entry)
                        current = next((item for item in valid_entries if active and item['id'] == active['id']), None)
                        return self.send(200, {'enabled': True, 'active': current, 'snapshots': valid_entries,
                                               'damaged_count': damaged_count,
                                               'active_unavailable': active is not None and current is None})
                except (sqlite3.Error, OSError, ValueError):
                    return self.send(503, {'error': 'Fictional snapshot workspace is unavailable.'})
            if self.path == '/api/hr/requests':
                from core.hr_requests import HRRequestStore
                with HRRequestStore(service.domain_paths['hr']) as requests:
                    return self.send(200, {'requests': requests.list_requests()})
            if self.path in ASSETS:
                name, kind = ASSETS[self.path]
                return self.send(200, (ROOT / 'ui' / name).read_bytes(), kind)
            self.send(404, {'error': 'Not found.'})

        def do_POST(self):
            if not self.allowed():
                return self.send(403, {'error': 'Cross-origin requests are blocked.'})
            if self.path not in ('/api/ask', '/api/hr/propose', '/api/hr/confirm',
                                 '/api/import/preview', '/api/import/download',
                                 '/api/snapshots/publish', '/api/snapshots/activate',
                                 '/api/snapshots/ask'):
                return self.send(404, {'error': 'Not found.'})
            if self.path != '/api/ask':
                expected_origin = f'http://127.0.0.1:{self.server.server_port}'
                if (self.headers.get('Origin') != expected_origin or
                        not secrets.compare_digest(self.headers.get('X-Entai-Token', ''), csrf_token)):
                    return self.send(403, {'error': 'Refresh this page and try again.'})
            if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                return self.send(415, {'error': 'Send JSON.'})
            try:
                size = int(self.headers.get('Content-Length', '0'))
                max_size = 1_600_000 if self.path in ('/api/import/preview', '/api/import/download',
                                                      '/api/snapshots/publish') else 16000
                if not 0 < size <= max_size:
                    return self.send(413, {'error': 'Request is too large or empty.'})
                payload = json.loads(self.rfile.read(size), object_pairs_hook=_unique_object)
                if self.path.startswith('/api/snapshots/'):
                    if snapshot_workspace is None:
                        return self.send(404, {'error': 'Fictional snapshot workspace is disabled.'})
                    if not isinstance(payload, dict):
                        raise ValueError('Invalid snapshot request.')
                    with SnapshotStore(snapshot_workspace) as snapshots:
                        if self.path.endswith('/publish'):
                            required = {'synthetic', 'filename', 'content', 'version', 'digest'}
                            if set(payload) != required or payload['synthetic'] is not True:
                                raise ValueError('Invalid fictional import request.')
                            review = preview_documents([{'name': payload['filename'], 'content': payload['content']}],
                                                       payload['version'])
                            return self.send(200, snapshots.publish(review, payload['digest']))
                        if self.path.endswith('/activate') and set(payload) == {'snapshot_id'}:
                            return self.send(200, snapshots.activate(payload['snapshot_id']))
                        if self.path.endswith('/ask') and set(payload) == {'snapshot_id', 'question'}:
                            validate_question(payload['question'])
                            policies = snapshots.get_policies(payload['snapshot_id'])
                            # The derived index is per request and is never the active HR index.
                            with Store(':memory:') as index:
                                index.index_policies(policies)
                                result = PolicyAssistant(index).ask(payload['question'])
                            result['snapshot_id'] = payload['snapshot_id']
                            return self.send(200, result)
                        raise ValueError('Invalid snapshot request.')
                if self.path in ('/api/import/preview', '/api/import/download'):
                    required = {'synthetic', 'filename', 'content', 'version'}
                    if self.path.endswith('/download'):
                        required.add('digest')
                    if not isinstance(payload, dict) or set(payload) != required or payload['synthetic'] is not True:
                        raise ValueError('Invalid fictional import request.')
                    review = preview_documents([{'name': payload['filename'], 'content': payload['content']}],
                                               payload['version'])
                    if self.path.endswith('/preview'):
                        return self.send(200, review)
                    digest = payload['digest']
                    if (not isinstance(digest, str) or len(digest) != 64
                            or any(c not in '0123456789abcdef' for c in digest)
                            or not secrets.compare_digest(digest, review['review_digest'])):
                        raise ValueError('Preview no longer matches.')
                    return self.send(200, review['policies'], download=True)
                if self.path in ('/api/hr/propose', '/api/hr/confirm'):
                    from core.hr_requests import HRRequestStore
                    if not isinstance(payload, dict):
                        raise ValueError('Invalid request.')
                    with HRRequestStore(service.domain_paths['hr']) as requests:
                        if self.path.endswith('/propose') and set(payload) == {'employee_id', 'summary'}:
                            return self.send(200, requests.propose(payload['employee_id'], payload['summary']))
                        if self.path.endswith('/confirm') and set(payload) == {'id', 'digest'}:
                            return self.send(200, requests.confirm(payload['id'], payload['digest']))
                        raise ValueError('Invalid request.')
                if (not isinstance(payload, dict) or not {'question', 'mode'}.issubset(payload)
                        or set(payload) - {'question', 'mode', 'domain'}):
                    raise ValueError('Provide question and mode.')
                validate_question(payload['question'])
                result = service.ask(payload['question'], payload['mode'], payload.get('domain', 'hr'))
                self.send(200, result)
            except (ValueError, UnicodeError, RecursionError):
                if self.path.startswith('/api/snapshots/'):
                    self.send(400, {'error': 'Invalid snapshot, question, or changed preview.'})
                elif self.path.startswith('/api/import/'):
                    self.send(400, {'error': 'Invalid fictional document or preview changed. Review the input and try again.'})
                else:
                    self.send(400, {'error': 'Invalid request, model busy, or demo budget exhausted. Use a question of at most 2000 characters.'})
            except (sqlite3.Error, OSError):
                self.send(503, {'error': 'Local workspace is unavailable.'})

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.daemon_threads = True
    return server


def main():
    parser = argparse.ArgumentParser(description='entAI local policy workspace')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--db', default='data/hr_demo.db')
    parser.add_argument('--snapshot-workspace', help='Trusted local directory for isolated fictional policy versions')
    parser.add_argument('--scenario', choices=['standard', 'conflict'], default='standard',
                        help='Use fictional unresolved conflict policies for a demo')
    args = parser.parse_args()
    path = Path(args.db)
    path.parent.mkdir(parents=True, exist_ok=True)
    domain_paths = {'hr': path}
    for domain in catalog():
        if domain == 'hr':
            continue
        domain_path = path.with_name(path.stem + '_' + domain + path.suffix)
        domain_paths[domain] = domain_path
    model = configured_model(settings())
    server = make_server(path, args.port, model, domain_paths, snapshot_workspace=args.snapshot_workspace)
    try:
        with ExitStack() as stack:
            # Bind and acquire every lease before changing any index.
            for domain_path in domain_paths.values():
                stack.enter_context(DatabaseLease(domain_path))
            for domain, domain_path in domain_paths.items():
                policies = (json.loads((ROOT / 'domains/hr/eval_conflicts.json').read_text(encoding='utf-8'))
                            if domain == 'hr' and args.scenario == 'conflict' else load_policies(domain))
                with Store(domain_path) as store:
                    store.index_policies(policies)
            print(f'entAI: http://127.0.0.1:{server.server_port} (Ctrl+C to stop)', flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
