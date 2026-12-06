"""Exercise two approved upstream attempts in one isolated synthetic cloud session."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4
import wave

import requests
from websockets.sync.client import connect

from dataset_common import DEFAULT_DATA, read_collection
from verify_cloud_run import API, ORIGIN, PROJECT, REGION, SERVICE, cloud_auth, credentials, gcloud, require


def pcm(path):
    with wave.open(str(path), 'rb') as sample:
        require((sample.getframerate(), sample.getnchannels(), sample.getsampwidth()) == (16000, 1, 2),
                'A synthetic fixture must be mono PCM16 at 16 kHz.')
        return sample.readframes(sample.getnframes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--initial', required=True, type=Path)
    parser.add_argument('--correction', required=True, type=Path)
    args = parser.parse_args()
    initial, correction = pcm(args.initial), pcm(args.correction)
    service = json.loads(gcloud('run', 'services', 'describe', SERVICE, f'--project={PROJECT}',
                                f'--region={REGION}', '--format=json'))
    target = next(row for row in service['status']['traffic'] if row.get('tag') == 'p01122-live')
    require(not target.get('percent'), 'Run only against the zero-traffic release candidate.')
    backend = target['url']
    require(backend == 'https://p01122-live---bhashakarya-api-5nxaxf5zsa-el.a.run.app', 'Unexpected release target.')
    for path, status in (('/health', 200), ('/docs', 404), ('/ready', 401), ('/api/v1/auth/me', 401)):
        require(requests.get(backend + path, timeout=15).status_code == status, f'Preflight failed for {path}.')
    firebase_key, signup_disabled = cloud_auth()
    require(signup_disabled, 'Signup must stay disabled.')
    employees = read_collection(DEFAULT_DATA, 'employees')
    account = credentials(firebase_key, 'demo-a-01', employees['demo-a-01'])

    def request(method, route, status=200, data=None, key=None):
        headers = {**account, 'Origin': ORIGIN}
        if key:
            headers['Idempotency-Key'] = str(key)
        result = requests.request(method, backend + API + route, headers=headers, json=data, timeout=20)
        require(result.status_code == status, f'{method} {route} returned HTTP {result.status_code}.')
        return result.json()

    require(request('GET', '/agent/config') == {'provider': 'gemini_live', 'voice_enabled': True}, 'Provider mismatch.')
    inventory = '/inventory?plant_id=plant-a&part_id=sp-006&warehouse_id=wh-a-01'
    baseline = request('GET', inventory)
    session = request('POST', '/contexts', 201, {'plant_id': 'plant-a', 'equipment_id': 'a-c-07'})['session_id']
    ticket = request('POST', '/voice/tickets', 201, {'plant_id': 'plant-a', 'session_id': session, 'context_version': 0})['ticket']
    socket_url = backend.replace('https://', 'wss://', 1) + API + '/ws/voice'
    with connect(socket_url, origin=ORIGIN, open_timeout=15) as socket:
        begin = monotonic()

        def send(kind, body=None):
            socket.send(json.dumps({'v': 1, 'id': str(uuid4()), 'type': kind, 'payload': body or {}}))

        def receive():
            frame = json.loads(socket.recv(timeout=30))
            if frame['type'] == 'error':
                raise ValueError('Gateway error ' + frame['payload']['code'])
            if frame['type'] in {'session.ready', 'input.ready', 'playback.stop', 'provider.interrupted', 'context.updated'}:
                print(f'{frame["type"]} at {round((monotonic()-begin)*1000)} ms, generation {frame["payload"].get("generation")}')
            return frame

        def until(kind):
            for _ in range(250):
                frame = receive()
                if frame['type'] == kind:
                    return frame['payload']
            raise ValueError('Expected ' + kind)

        def speak(data):
            for seq, position in enumerate(range(0, len(data), 640)):
                send('audio.in', {'chunk_seq': seq, 'pcm_b64': b64encode(data[position:position+640].ljust(640, b'\0')).decode()})
                sleep(0.02)
            send('input.end')

        send('session.start', {'ticket': ticket, 'id_token': account['Authorization'].split(' ', 1)[1],
                              'locale': 'en-IN', 'mode': 'barge_in'})
        until('session.ready')
        send('input.start', {'allow_proposal': True})
        until('input.ready')
        speak(initial)
        old = None
        audio = False
        sources = 0
        for _ in range(350):
            frame = receive()
            kind, body = frame['type'], frame['payload']
            if kind == 'action.updated':
                old = body['action']
            elif kind == 'audio.out':
                audio = True
            elif kind == 'knowledge.citations':
                sources += len(body['citations'])
            elif kind == 'turn.completed' and not old:
                break
            if old and audio:
                break
        print('Initial audio returned:', audio, '| initial draft present:', bool(old), '| citation frames seen:', sources)
        require(audio and old and old['kind'] == 'work_order' and old['payload']['equipment_id'] == 'a-c-07',
                'The first generation did not safely prepare the expected C-07 work order. No correction opened.')
        send('input.barge', {'generation': 1})
        until('input.ready')
        speak(correction)
        updated = None
        fresh = None
        corrections = []
        corrected_audio = False
        for _ in range(450):
            frame = receive()
            kind, body = frame['type'], frame['payload']
            if body.get('generation') != 2:
                continue
            if kind == 'context.updated':
                updated = body['context']
            elif kind == 'audio.out':
                corrected_audio = True
            elif kind == 'action.updated':
                fresh = body['action']
            elif kind == 'knowledge.citations':
                sources += len(body['citations'])
            elif kind == 'agent.activity':
                corrections = [(event['kind'], event.get('tool'), event.get('code')) for event in body['events']]
            elif kind == 'turn.completed':
                break
        print('Replacement audio:', corrected_audio, '| sources:', sources, '| activity:', corrections)
        require(updated and updated['equipment_id'] == 'a-c-08' and updated['context_version'] == 1
                and old['id'] in updated['invalidated_ids'], 'No verified correction to C-08 and invalidation.')
        require(fresh and fresh['kind'] == 'work_order' and fresh['payload']['equipment_id'] == 'a-c-08',
                'The corrected turn did not produce a safe non-stock work order.')

    request('POST', '/actions/' + old['id'] + '/confirm', 409,
            {'decision': 'confirm', 'payload_hash': old['payload_hash'], 'context_version': 0}, uuid4())
    decision = {'decision': 'confirm', 'payload_hash': fresh['payload_hash'], 'context_version': 1}
    action_key = uuid4()
    route = '/actions/' + fresh['id'] + '/confirm'
    first = request('POST', route, 200, decision, action_key)
    replay = request('POST', route, 200, decision, action_key)
    require(first['receipt'] == replay['receipt'], 'Replay receipt mismatch.')
    receipt = first['receipt']['record_id']
    require(request('GET', '/work-orders/' + receipt)['payload']['equipment_id'] == 'a-c-08', 'Receipt equipment mismatch.')
    require(request('GET', inventory) == baseline, 'Baseline stock changed.')
    wow = request('GET', '/dashboard?plant_id=plant-a').get('wow')
    require(wow and wow['receipt']['record_id'] == receipt and wow.get('timeline'), 'WOW timeline did not match receipt.')
    print('Verified cloud work order, idempotent receipt and WOW timeline:', receipt)


if __name__ == '__main__':
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit(f'Final release verification failed: {type(error).__name__}.') from None
