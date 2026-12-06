"""Exercise the hosted correction protocol against a zero-traffic mock revision."""
from base64 import b64encode
import json
from uuid import uuid4

import requests
from websockets.sync.client import connect

from dataset_common import DEFAULT_DATA, read_collection
from verify_cloud_run import API, ORIGIN, PROJECT, REGION, SERVICE, cloud_auth, credentials, gcloud, require


def main():
    metadata = json.loads(gcloud('run', 'services', 'describe', SERVICE, f'--project={PROJECT}',
                                 f'--region={REGION}', '--format=json'))
    candidate = next(row for row in metadata['status']['traffic'] if row.get('tag') == 'p01122-admission')
    url = candidate['url']
    require(not candidate.get('percent') and url == 'https://p01122-admission---bhashakarya-api-5nxaxf5zsa-el.a.run.app',
            'Unexpected recovery verification target.')
    key, signup_disabled = cloud_auth()
    require(signup_disabled, 'Public signup must remain disabled.')
    employees = read_collection(DEFAULT_DATA, 'employees')
    account = credentials(key, 'demo-a-01', employees['demo-a-01'])
    other = credentials(key, 'demo-a-04', employees['demo-a-04'])

    def request(method, path, status=200, *, data=None, action_key=None, actor=account):
        headers = {**actor, 'Origin': ORIGIN}
        if action_key:
            headers['Idempotency-Key'] = str(action_key)
        result = requests.request(method, url + API + path, headers=headers, json=data, timeout=20)
        require(result.status_code == status, f'{method} {path} returned {result.status_code}, expected {status}.')
        return result.json()

    require(request('GET', '/agent/config') == {'provider': 'mock', 'voice_enabled': False}, 'Candidate is not mock.')
    stock_query = '/inventory?plant_id=plant-a&part_id=sp-006&warehouse_id=wh-a-01'
    previous_stock = request('GET', stock_query)
    session = request('POST', '/contexts', 201, data={'plant_id': 'plant-a', 'equipment_id': 'a-c-07'})['session_id']
    request('GET', f'/contexts/{session}', 404, actor=other)
    action = request('POST', '/actions', 201, action_key=uuid4(), data={
        'kind': 'work_order', 'plant_id': 'plant-a', 'session_id': session, 'context_version': 0,
        'payload': {'equipment_id': 'a-c-07', 'issue': 'P011.2.3 disposable correction draft', 'priority': 'routine'},
    })

    def ticket(version):
        return request('POST', '/voice/tickets', 201, data={
            'plant_id': 'plant-a', 'session_id': session, 'context_version': version,
        })['ticket']

    def make_start(value):
        return {'ticket': value, 'id_token': account['Authorization'].split(' ', 1)[1],
                'locale': 'en-IN', 'mode': 'barge_in', 'correction_probe': {'asset_code': 'C-08', 'quantity': 2}}

    endpoint = url.replace('https://', 'wss://', 1) + API + '/ws/voice'
    for version in (0, 1):
        with connect(endpoint, origin=ORIGIN, open_timeout=15) as socket:
            def send(kind, payload=None):
                socket.send(json.dumps({'v': 1, 'id': str(uuid4()), 'type': kind, 'payload': payload or {}}))

            def wait_for(kind):
                for _ in range(20):
                    message = json.loads(socket.recv(timeout=15))
                    if message['type'] == 'error':
                        raise ValueError('Gateway refused the probe: ' + message['payload']['code'])
                    if message['type'] == kind:
                        return message['payload']
                raise ValueError(f'Missing protocol event {kind}.')

            def audio():
                send('audio.in', {'chunk_seq': 0, 'pcm_b64': b64encode(bytes(640)).decode()})
                send('input.end')

            send('session.start', make_start(ticket(version)))
            ready = wait_for('session.ready')
            require(ready['ai_provider'] == 'mock' and ready['context_version'] == version,
                    'Unexpected provider or stale reconnect context.')
            if version:
                require(ready['equipment_id'] == 'a-c-08', 'Reconnect restored obsolete equipment.')
                continue
            send('input.start', {'allow_proposal': True})
            wait_for('input.ready')
            audio()
            wait_for('audio.out')
            send('input.barge', {'generation': 1, 'playback_stop_ms': 0})
            require(wait_for('playback.stop')['generation'] == 1, 'The wrong generation was interrupted.')
            require(wait_for('input.ready')['generation'] == 2, 'The replacement generation did not open.')
            audio()
            change = wait_for('context.updated')['context']
            require(change['context_version'] == 1 and change['equipment_id'] == 'a-c-08'
                    and change['invalidated_ids'] == [action['id']], 'Correction transaction did not advance safely.')
            replacement = wait_for('action.updated')['action']
            require(replacement['kind'] == 'work_order' and replacement['payload']['equipment_id'] == 'a-c-08',
                    'Corrected proposal was missing or out of scope.')
            wait_for('turn.completed')

    before = request('GET', '/actions/' + action['id'])
    require(before['status'] == 'invalidated', 'Original draft survived correction.')
    request('POST', '/actions/' + action['id'] + '/confirm', 409, action_key=uuid4(), data={
        'payload_hash': action['payload_hash'], 'decision': 'confirm', 'context_version': 0,
    })
    committed_key = uuid4()
    confirm_path = '/actions/' + replacement['id'] + '/confirm'
    decision = {'payload_hash': replacement['payload_hash'], 'decision': 'confirm', 'context_version': 1}
    committed = request('POST', confirm_path, action_key=committed_key, data=decision)
    replay = request('POST', confirm_path, action_key=committed_key, data=decision)
    require(committed['receipt'] == replay['receipt'], 'The replay returned a different receipt.')
    record = request('GET', '/work-orders/' + committed['receipt']['record_id'])
    require(record['payload']['equipment_id'] == 'a-c-08' and request('GET', stock_query) == previous_stock,
            'Record or unchanged stock verification failed.')
    print('Cloud mock WSS: interruption, delayed transcript, C-08, stale confirmation, reconnect and idempotency passed.')
    print('Synthetic work-order receipt:', committed['receipt']['record_id'], '| Baseline stock unchanged.')


if __name__ == '__main__':
    try:
        main()
    except (KeyError, ValueError) as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit(f'Cloud mock correction failed: {type(error).__name__}.') from None
