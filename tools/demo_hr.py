"""Run an isolated fictional HR API walkthrough, with no provider calls.

Run as ``python -m tools.demo_hr`` from the project root. The explicit
confirmation below simulates the reviewer's decision for this scripted demo.
"""
import http.client
import json
from pathlib import Path
import tempfile
from threading import Thread

from core.runtime import load_hr_policies
from core.storage import Store
from core.web import make_server


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run():
    with tempfile.TemporaryDirectory(prefix='entai-hr-demo-') as tmp:
        db = Path(tmp) / 'demo.db'
        with Store(db) as store:
            store.index_policies(load_hr_policies())
        # model=None ensures this run never reads credentials or calls a provider.
        server = make_server(db, port=0, model=None, domain_paths={'hr': db})
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        origin = f'http://127.0.0.1:{server.server_port}'

        def request(method, path, payload=None, headers=None, expected_status=200):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
            try:
                connection.request(method, path, body=json.dumps(payload) if payload is not None else None,
                                   headers=headers or {})
                response = connection.getresponse()
                data = json.loads(response.read())
                require(response.status == expected_status,
                        f'{method} {path} returned HTTP {response.status}, expected {expected_status}')
                return data
            finally:
                connection.close()

        try:
            company = request('GET', '/api/demo-company')
            require(company['company']['fictional'], 'Expected the fictional demo company.')
            employee = next(e for e in company['employees'] if e['employee_id'] == 'SYN001')
            traveller = next(e for e in company['employees'] if e['employee_id'] == 'SYN002')
            headers = {'Content-Type': 'application/json'}
            supported = request('POST', '/api/ask',
                                {'question': 'What is the annual leave allowance?',
                                 'mode': 'baseline', 'domain': 'hr'}, headers)
            evidence = next((e for e in supported['evidence'] if e['id'] == 'annual-leave'), None)
            require(evidence is not None and '15 days' in evidence['text'],
                    'The annual leave sample evidence was not returned.')
            travel = request('POST', '/api/ask',
                             {'question': 'What is the hotel accommodation nightly cap for a domestic stay?',
                              'mode': 'baseline', 'domain': 'hr'}, headers)
            hotel = next((e for e in travel['evidence'] if e['id'] == 'hotel-accommodation'), None)
            require(hotel is not None and 'USD 225' in hotel['text'],
                    'The domestic hotel sample evidence was not returned.')
            eligibility = request('POST', '/api/ask',
                                  {'question': 'What does the maternity leave policy say about eligibility?',
                                   'mode': 'baseline', 'domain': 'hr'}, headers)
            maternity = next((e for e in eligibility['evidence'] if e['id'] == 'maternity-leave'), None)
            require(maternity is not None and 'does not determine eligibility' in maternity['text'],
                    'Expected maternity policy evidence and its eligibility limitation.')
            missing = request('POST', '/api/ask',
                              {'question': 'What is the adoption leave policy?',
                               'mode': 'model', 'domain': 'hr'}, headers)
            require(missing['status'] == 'insufficient_evidence' and not missing['evidence'],
                    'The missing policy did not produce an abstention.')

            token = request('GET', '/api/hr/session')['token']
            review_headers = {**headers, 'Origin': origin, 'X-Entai-Token': token}
            proposal = request('POST', '/api/hr/propose',
                               {'employee_id': employee['employee_id'],
                                'summary': 'Please review my annual leave around the product release.'},
                               review_headers)
            require(request('GET', '/api/hr/requests')['requests'] == [],
                    'A proposal must not create a confirmed request.')
            request('POST', '/api/hr/confirm', {'id': proposal['id'], 'digest': '0' * 64},
                    review_headers, expected_status=400)
            require(request('GET', '/api/hr/requests')['requests'] == [],
                    'A mismatched review digest must not create a request.')
            confirmation = {'id': proposal['id'], 'digest': proposal['digest']}
            first = request('POST', '/api/hr/confirm', confirmation, review_headers)
            second = request('POST', '/api/hr/confirm', confirmation, review_headers)
            records = request('GET', '/api/hr/requests')['requests']
            require(first == second and records == [first] and first['status'] == 'pending_review',
                    'Expected one idempotent pending-review request.')
            travel_summary = 'Please review my domestic customer workshop hotel request.'
            proposal2 = request('POST', '/api/hr/propose',
                                {'employee_id': traveller['employee_id'], 'summary': travel_summary},
                                review_headers)
            require(request('GET', '/api/hr/requests')['requests'] == [first],
                    'A second proposal must not create a request before confirmation.')
            travel_confirmation = {'id': proposal2['id'], 'digest': proposal2['digest']}
            travel_first = request('POST', '/api/hr/confirm', travel_confirmation, review_headers)
            travel_repeat = request('POST', '/api/hr/confirm', travel_confirmation, review_headers)
            records = request('GET', '/api/hr/requests')['requests']
            require(travel_first == travel_repeat and travel_first['employee_id'] == 'SYN002'
                    and travel_first['summary'] == travel_summary and travel_first['status'] == 'pending_review'
                    and len(records) == 2 and {r['id'] for r in records} == {first['id'], travel_first['id']},
                    'Expected two distinct idempotent pending-review requests.')
            return {
                'company': company['company']['name'], 'employee': employee['name'],
                'supported_question': {'source': evidence['source'], 'excerpt': evidence['text']},
                'missing_question': {'status': missing['status'], 'answer': missing['answer']},
                'eligibility_scenario': {'source': maternity['source'], 'excerpt': maternity['text'],
                                         'scope': 'Evidence only; no eligibility decision.'},
                'review': {'summary': proposal['summary'], 'status': first['status'],
                           'invalid_digest_rejected': True, 'repeat_confirmation_same_request': True},
                'travel_scenario': {'employee': traveller['name'], 'source': hotel['source'],
                                    'excerpt': hotel['text'], 'summary': travel_first['summary'],
                                    'status': travel_first['status'], 'repeat_confirmation_same_request': True},
                'scope': 'Offline scripted API walkthrough; simulated confirmation; no model or browser.',
            }
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, ensure_ascii=False))
