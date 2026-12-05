"""Compare the isolated evaluation and default Firestore records to fixture IDs."""

import argparse
import json
import re

from google.auth.credentials import AnonymousCredentials
from google.cloud import firestore

from dataset_common import COUNTS, DEFAULT_DATA, ROOT, read_collection
from local_emulators import LocalConfig, PROJECT

BUSINESS = ('work_orders','stock_reservations','transfer_requests','procurement_requests')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'test-p007-[0-9a-f]{16}',args.database):
        parser.error('Supply the isolated P009 database name.')
    LocalConfig.from_env()
    clients = [firestore.Client(project=PROJECT,database=db,credentials=AnonymousCredentials())
               for db in ('(default)',args.database)]
    default, trial = clients
    try:
        originals = {name:{item.id for item in default.collection(name).stream()} for name in COUNTS}
        fixture_ids = {name:set(read_collection(DEFAULT_DATA,name)) for name in COUNTS}
        changes = {}
        for name in BUSINESS:
            actual = {item.id for item in trial.collection(name).stream()}
            changes[name] = {'new':len(actual-fixture_ids[name]),'missing':len(fixture_ids[name]-actual)}
        snapshot = {}
        for warehouse, part in [('wh-a-01','sp-001'),('wh-b-01','sp-001'),('wh-a-01','sp-006')]:
            key = f'{warehouse}~{part}'
            row = trial.collection('inventory').document(key).get().to_dict()
            snapshot[key] = row['available_quantity'] if row else None
        output = {'default_ids_match':originals==fixture_ids,'default_record_count':sum(map(len,originals.values())),
                  'default_collections':len(originals),'isolated_business_changes':changes,'fixture_availability':snapshot}
        (ROOT/'evaluation-results/p009/readback.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
        print(output)
        assert output['default_ids_match'] and not any(value for item in changes.values() for value in item.values())
        assert snapshot['wh-a-01~sp-001']==0 and snapshot['wh-b-01~sp-001']>=1 and snapshot['wh-a-01~sp-006']>=2
    finally:
        for client in clients:
            client.close()


if __name__=='__main__':
    main()
