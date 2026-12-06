"""Verify the zero-traffic P011.2.2 admission revision without calling Gemini."""
import json
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from socket import SHUT_RDWR
from time import monotonic, sleep
from uuid import uuid4

from google.cloud import firestore
import requests
from websockets.exceptions import InvalidStatus
from websockets.sync.client import connect

from dataset_common import DEFAULT_DATA, read_collection
from verify_cloud_run import API, ORIGIN, PROJECT, REGION, SERVICE, cloud_auth, credentials, gcloud, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recovery-only', action='store_true')
    args = parser.parse_args()
    service = json.loads(gcloud('run', 'services', 'describe', SERVICE, f'--project={PROJECT}',
                                f'--region={REGION}', '--format=json'))
    candidate = next(row for row in service['status']['traffic'] if row.get('tag') == 'p01122-admission')
    require(not candidate.get('percent'), 'Admission verification requires a zero-traffic revision.')
    url = candidate['url']
    require(url == 'https://p01122-admission---bhashakarya-api-5nxaxf5zsa-el.a.run.app', 'Unexpected revision URL.')
    api_key, signup_disabled = cloud_auth()
    require(signup_disabled, 'Public signup must stay disabled.')
    employees = read_collection(DEFAULT_DATA, 'employees')
    tech, supervisor = (credentials(api_key, uid, employees[uid]) for uid in ('demo-a-01', 'demo-a-04'))
    ledger = firestore.Client(project=PROJECT, database='(default)').document('voice_admission/gateway')

    def call(method, path, expected=200, *, account=tech, body=None, extra=None):
        response = requests.request(method, url + API + path,
                                    headers={**account, **(extra or {})}, json=body, timeout=20)
        require(response.status_code == expected, f'{method} {path.split("?")[0]} returned {response.status_code}.')
        return response.json()

    def context(account):
        return call('POST', '/contexts', 201, account=account, body={'plant_id': 'plant-a', 'equipment_id': 'a-c-07'})['session_id']

    tech_session, supervisor_session = context(tech), context(supervisor)

    def issue(account=tech, session=tech_session, version=0, status=201):
        value = call('POST', '/voice/tickets', status, account=account, extra={'Origin': ORIGIN},
                     body={'plant_id': 'plant-a', 'session_id': session, 'context_version': version})
        return value.get('ticket')

    def socket(origin=ORIGIN):
        return connect(url.replace('https://', 'wss://', 1) + API + '/ws/voice', origin=origin, open_timeout=12)

    def start(stream, ticket, account=tech):
        body = {'ticket': ticket, 'locale': 'en-IN', 'mode': 'push_to_talk'}
        if account:
            body['id_token'] = account['Authorization'].split(' ', 1)[1]
        stream.send(json.dumps({'v': 1, 'id': str(uuid4()), 'type': 'session.start', 'payload': body}))
        return json.loads(stream.recv(timeout=15))

    def denial(ticket, code, account=tech):
        with socket() as stream:
            reply = start(stream, ticket, account)
            require(reply['type'] == 'error' and reply['payload']['code'] == code, f'Expected socket error {code}.')

    def lease():
        return (ledger.get(timeout=12).to_dict() or {}).get('leases', {}).get('demo-a-01')

    def wait_release():
        for _ in range(12):
            if not lease():
                return
            sleep(0.5)
        raise ValueError('Closed socket did not release the lease.')

    if args.recovery_only:
        with socket() as broken:
            require(start(broken, issue())['type'] == 'session.ready', 'Abnormal-close probe could not acquire the lease.')
            broken.socket.shutdown(SHUT_RDWR)
        wait_release()

        @firestore.transactional
        def simulate_expired_lease(transaction):
            row = ledger.get(transaction=transaction, timeout=12).to_dict()
            require(not row['leases'], 'Another session holds the admission ledger.')
            transaction.update(ledger, {'leases': {'demo-a-01': {
                'id': 'p01122-expired-probe', 'expires_at': datetime.now(timezone.utc) - timedelta(seconds=10),
            }}})

        simulate_expired_lease(ledger._client.transaction())
        with socket() as recovered:
            require(start(recovered, issue())['type'] == 'session.ready', 'An expired lease blocked reconnect.')
        wait_release()
        print('Abrupt TCP drop released its cloud lease; the deployed gateway also recovered from an injected expired lease.')
        return

    try:
        with socket('https://outside.example'):
            raise ValueError('Unexpected cross-origin WebSocket upgrade.')
    except InvalidStatus as error:
        require(error.response.status_code == 403, 'Unexpected wrong-origin response.')
    issue(tech, supervisor_session, status=404)
    call('GET', '/dashboard?plant_id=plant-b', 403)
    call('GET', '/approvals?plant_id=plant-a', 403)
    stock_path = '/inventory?plant_id=plant-a&part_id=sp-006&warehouse_id=wh-a-01'
    stock = call('GET', stock_path)
    expired = issue()
    expires_at = monotonic() + 31
    shared = issue()
    denial(shared, 'VOICE_AUTH_REQUIRED', {})
    denial(shared, 'VOICE_TICKET_INVALID', supervisor)

    with socket() as first, socket() as second:
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(lambda stream: start(stream, shared), (first, second)))
        winners = [reply for reply in replies if reply['type'] == 'session.ready']
        require(len(winners) == 1 and winners[0]['payload']['ai_provider'] == 'mock', 'Expected exactly one mock lease winner.')
        original = lease()
        require(original is not None, 'Shared Firestore lease missing.')
        denial(shared, 'VOICE_TICKET_INVALID')
        other = issue(supervisor, supervisor_session)
        denial(other, 'VOICE_RATE_LIMIT', supervisor)
        sleep(11)
        renewed = lease()
        require(renewed and renewed['id'] == original['id'] and renewed['expires_at'] > original['expires_at'],
                'Active lease was not renewed.')
        print('Shared cloud lease acquired atomically and renewed; simultaneous, replay and cross-user checks passed.')
        print('Observed accepting gateway marker:', winners[0]['payload']['instance'])

    wait_release()
    sleep(max(0, expires_at - monotonic()))
    denial(expired, 'VOICE_TICKET_INVALID')
    print('Expired ticket rejected; prior connection lease released.')

    idempotency = {'Idempotency-Key': str(uuid4())}
    draft = call('POST', '/actions', 201, extra=idempotency, body={
        'kind': 'work_order', 'plant_id': 'plant-a', 'session_id': tech_session, 'context_version': 0,
        'payload': {'equipment_id': 'a-c-07', 'issue': 'P011.2.2 admission verification', 'priority': 'routine'},
    })
    stale = issue()
    call('PATCH', f'/contexts/{tech_session}', body={'context_version': 0, 'equipment_id': 'a-c-08'})
    with socket() as old:
        rejected = start(old, stale)
        require(rejected['type'] == 'error' and rejected['payload']['code'] == 'STALE_CONTEXT', 'Obsolete ticket survived correction.')
    action_path = '/actions/' + draft['id']
    require(call('GET', action_path)['status'] == 'invalidated', 'Draft was not invalidated.')
    call('POST', action_path + '/confirm', 409, extra={'Idempotency-Key': str(uuid4())}, body={
        'decision': 'confirm', 'context_version': 0, 'payload_hash': draft['payload_hash'],
    })
    with socket() as fresh:
        result = start(fresh, issue(version=1))
        require(result['type'] == 'session.ready' and result['payload']['context_version'] == 1, 'Corrected reconnect failed.')
        print('Observed reconnect gateway marker:', result['payload']['instance'])
    require(call('GET', stock_path) == stock, 'Baseline inventory changed.')
    print('Cloud scope, stale draft/confirmation rejection, reconnect and inventory checks passed. Gemini attempts: 0.')


if __name__ == '__main__':
    try:
        main()
    except ValueError as problem:
        raise SystemExit(str(problem)) from None
    except Exception as error:
        raise SystemExit(f'Cloud admission checks failed: {type(error).__name__}.') from None
