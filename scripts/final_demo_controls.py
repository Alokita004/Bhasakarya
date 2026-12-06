"""Copy an existing demo password privately or manage the reserved recording attempt."""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from time import monotonic, sleep

from google.cloud import firestore

from cloud_demo_credentials import demo_password
from dataset_common import ROOT
from verify_cloud_run import PROJECT, REGION, SERVICE, gcloud, require

sys.path.insert(0, str(ROOT))
from backend.app.config import JUDGE_VOICE_UID
from backend.app.ws.tickets import COLLECTION, DOCUMENT, FINAL_RELEASE_BUDGET, SESSION_SECONDS

ACCOUNTS = {'technician': ('demo-a-01', 'emp-001@bhashakarya.example'),
            'supervisor': ('demo-a-04', 'emp-004@bhashakarya.example'),
            'administrator': ('demo-a-05', 'emp-005@bhashakarya.example')}


def recording(action):
    if action == 'open':
        service = json.loads(gcloud('run', 'services', 'describe', SERVICE, f'--project={PROJECT}',
                                    f'--region={REGION}', '--format=json'))
        serving = next(row['revisionName'] for row in service['status']['traffic'] if row.get('percent') == 100)
        revision = json.loads(gcloud('run', 'revisions', 'describe', serving, f'--project={PROJECT}',
                                     f'--region={REGION}', '--format=json'))
        env = {row['name']: row.get('value') for row in revision['spec']['containers'][0]['env']}
        require(env.get('VOICE_CLOUD_TRIAL') == 'live' and env.get('AGENT_PROVIDER') == 'gemini_live'
                and env.get('GEMINI_MODEL') == 'gemini-4-live', 'The serving revision is in mock mode.')
    database = firestore.Client(project=PROJECT, database='(default)')
    budget = database.collection(COLLECTION).document(FINAL_RELEASE_BUDGET)

    @firestore.transactional
    def change(transaction):
        state = budget.get(transaction=transaction, retry=None, timeout=10).to_dict() or {}
        used = state.get('attempts', 0)
        if action == 'open':
            require(used == 2, 'The two verification slots must have been used and the recording slot must remain unused.')
        if action != 'status' and state:
            transaction.update(budget, {'recording_open': action == 'open'})
        return used, action == 'open' or (action == 'status' and state.get('recording_open') is True)

    used, opened = change(database.transaction())
    if action == 'open':
        # Opening first blocks new judge claims while their current connection drains.
        gateway = database.collection(COLLECTION).document(DOCUMENT)
        deadline = monotonic() + SESSION_SECONDS + 15
        while True:
            leases = (gateway.get(timeout=10).to_dict() or {}).get('leases', {})
            judge = leases.get(JUDGE_VOICE_UID)
            if not judge or judge['expires_at'] <= datetime.now(timezone.utc):
                break
            require(monotonic() < deadline, 'Recording is reserved. Wait for the current judge voice session to close.')
            sleep(2)
    status = 'spent' if used >= 3 else 'open' if opened else 'locked'
    print(f'Used {used}/3. Recording slot is {status}.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    copy = commands.add_parser('copy-password')
    copy.add_argument('role', choices=ACCOUNTS)
    live = commands.add_parser('recording')
    live.add_argument('action', choices=('status', 'open', 'close'))
    args = parser.parse_args()
    if args.command == 'recording':
        recording(args.action)
    else:
        uid, email = ACCOUNTS[args.role]
        subprocess.run(['clip.exe'], input=demo_password(uid).encode('ascii'), check=True, timeout=10)
        print(f'{email}. The password was copied to this Windows clipboard and was never printed.')


if __name__ == '__main__':
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit(f'Demo control failed: {type(error).__name__}.') from None
