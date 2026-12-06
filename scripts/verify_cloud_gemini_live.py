"""Run one approved synthetic English voice turn against the bounded Cloud Run revision."""
import json
import argparse
from base64 import b64encode
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4
import wave

import requests
from websockets.sync.client import connect

from dataset_common import DEFAULT_DATA, read_collection
from verify_cloud_run import API, ORIGIN, PROJECT, REGION, SERVICE, cloud_auth, credentials, gcloud, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clip', type=Path, default=Path('.tools/p008-3-c07.wav'))
    args = parser.parse_args()
    service = json.loads(gcloud('run', 'services', 'describe', SERVICE, f'--project={PROJECT}',
                                f'--region={REGION}', '--format=json'))
    target = next(row for row in service['status']['traffic'] if row.get('tag') == 'p01122-live')
    url = target['url']
    require(url == 'https://p01122-live---bhashakarya-api-5nxaxf5zsa-el.a.run.app', 'Unexpected live trial URL.')
    with wave.open(str(args.clip), 'rb') as recording:
        require((recording.getframerate(), recording.getnchannels(), recording.getsampwidth()) == (16000, 1, 2),
                'Voice fixture must be 16 kHz mono PCM16.')
        data = recording.readframes(recording.getnframes())
    key, signup_disabled = cloud_auth()
    require(signup_disabled, 'Public signup must stay disabled.')
    account = credentials(key, 'demo-a-01', read_collection(DEFAULT_DATA, 'employees')['demo-a-01'])

    def request(method, path, expected=200, body=None, *, parse_json=True):
        result = requests.request(method, url + API + path, headers={**account, 'Origin': ORIGIN}, json=body, timeout=20)
        require(result.status_code == expected, f'{path} returned HTTP {result.status_code}.')
        return result.json() if parse_json else result

    require(request('GET', '/agent/config') == {'provider': 'gemini_live', 'voice_enabled': True}, 'Wrong provider.')
    session = request('POST', '/contexts', 201, {'plant_id': 'plant-a', 'equipment_id': 'a-c-07'})['session_id']
    ticket = request('POST', '/voice/tickets', 201, {'plant_id': 'plant-a', 'session_id': session, 'context_version': 0})['ticket']
    with connect(url.replace('https://', 'wss://', 1) + API + '/ws/voice', origin=ORIGIN, open_timeout=15) as socket:
        def send(kind, body=None):
            socket.send(json.dumps({'v': 1, 'id': str(uuid4()), 'type': kind, 'payload': body or {}}))

        def receive(seconds):
            frame = json.loads(socket.recv(timeout=seconds))
            if frame['type'] == 'error':
                raise ValueError('Cloud voice returned ' + frame['payload']['code'] + '.')
            return frame

        started = monotonic()
        send('session.start', {'ticket': ticket, 'id_token': account['Authorization'].split(' ', 1)[1],
                              'locale': 'en-IN', 'mode': 'push_to_talk'})
        require(receive(15)['type'] == 'session.ready', 'Voice session admission failed.')
        print('Firebase-authenticated WSS ready in ms:', round((monotonic() - started) * 1000))
        send('input.start', {'allow_proposal': False})
        ready = receive(20)
        require(ready['type'] == 'input.ready', 'Gemini did not open the native input stream.')
        print('Gemini upstream setup in ms:', ready['payload'].get('upstream_open_ms'))
        first_input = monotonic()
        for index, offset in enumerate(range(0, len(data), 640)):
            send('audio.in', {'chunk_seq': index, 'pcm_b64': b64encode(data[offset:offset + 640].ljust(640, b'\0')).decode()})
            sleep(0.02)
        send('input.end')
        input_ended = monotonic()
        audio_frames = events = 0
        citations = []
        while (remaining := 55 - (monotonic() - input_ended)) > 0:
            frame = receive(remaining)
            kind = frame['type']
            if kind == 'audio.out':
                if not audio_frames:
                    print('First model audio after input end in ms:', round((monotonic() - input_ended) * 1000))
                    print('First model audio after first input frame in ms:', round((monotonic() - first_input) * 1000))
                audio_frames += 1
            elif kind == 'knowledge.citations':
                citations.extend(frame['payload']['citations'])
            elif kind == 'agent.activity':
                events += len(frame['payload']['events'])
            elif kind == 'turn.completed':
                require(frame['payload']['status'] == 'completed', 'The provider turn did not complete.')
                break
        else:
            raise ValueError('Timed out waiting for a completed provider turn.')
        print('Synthetic English voice evidence. Audio frames:', audio_frames, 'citations:', len(citations), 'events:', events)
        require(audio_frames > 0 and citations and events > 0, 'Missing real audio, citation or enterprise events.')
        for citation in citations:
            source_url = citation['url']
            require(source_url.startswith(API + '/') and citation['revision'] and citation['locator'],
                    'Citation omitted a source revision or location.')
            request('GET', source_url.removeprefix(API), parse_json=False)
        print('Authorized citation URLs resolved successfully.')


if __name__ == '__main__':
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit(f'Live verification failed: {type(error).__name__}.') from None
