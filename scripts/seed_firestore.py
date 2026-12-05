"""Insert validated fixtures in the local Firestore emulator and check read-back."""
from datetime import datetime
from urllib.parse import quote, urlencode

from dataset_common import COUNTS, TIMESTAMPS, parser, read_collection, run, utc
from dataset_schema import verify_key
from local_emulators import EmulatorError, LocalConfig, PROJECT
from validate_dataset import validate

DATABASE_NAME = f"projects/{PROJECT}/databases/(default)"
API = f"/v1/{DATABASE_NAME}/documents"
OWNER = "owner"  # Reserved emulator test identity, never used off loopback.


def encode(value, field=None):
    if value is None:
        return {"nullValue": None}
    if isinstance(value,bool):
        return {"booleanValue":value}
    if isinstance(value,int):
        return {"integerValue":str(value)}
    if isinstance(value,str):
        return {("timestampValue" if field in TIMESTAMPS else "stringValue"):value}
    if isinstance(value,list):
        return {"arrayValue":{"values":[encode(item) for item in value]}}
    if isinstance(value,dict):
        return {"mapValue":{"fields":encode_fields(value)}}
    raise ValueError(f"Unsupported Firestore value type for {field or '<item>'}.")


def encode_fields(data):
    return {key:encode(value,key) for key,value in data.items()}


def decode(value):
    kind, data = next(iter(value.items()))
    if kind == "integerValue":
        return int(data)
    if kind == "timestampValue":
        instant = datetime.fromisoformat(data)
        return utc(instant) if not instant.microsecond else data
    if kind == "mapValue":
        return decode_fields(data.get("fields",{}))
    if kind == "arrayValue":
        return [decode(item) for item in data.get("values",[])]
    return data


def decode_fields(data):
    return {key:decode(value) for key,value in data.items()}


class Firestore:
    def __init__(self, config, token=OWNER):
        self.endpoint = config.firestore
        self.token = token

    @staticmethod
    def doc_path(collection, key):
        if collection not in COUNTS or not verify_key(key):
            raise ValueError("Unexpected dataset collection or document ID.")
        return collection + "/" + quote(key,safe="")

    def get(self, collection, key):
        status, response = self.endpoint.request("GET",f"{API}/{self.doc_path(collection,key)}",
                                                 token=self.token,allowed=(200,404))
        return None if status == 404 else decode_fields(response.get("fields",{}))

    def all(self, collection):
        if collection not in COUNTS:
            raise ValueError("Unexpected dataset collection.")
        records = {}
        query = {"pageSize":100}
        while True:
            _, response = self.endpoint.request("GET",f"{API}/{collection}?{urlencode(query)}", token=self.token)
            records.update({item["name"].rsplit("/",1)[-1]:decode_fields(item.get("fields",{}))
                            for item in response.get("documents",[])})
            next_token = response.get("nextPageToken")
            if not next_token:
                return records
            query["pageToken"] = next_token

    def create_many(self, collection, records):
        writes = []
        for key, fields in records.items():
            name = self.doc_path(collection,key)
            writes.append({"update":{"name":f"{DATABASE_NAME}/documents/{name}","fields":encode_fields(fields)},
                           "currentDocument":{"exists":False}})
        if writes:
            self.endpoint.request("POST",API+":commit",{"writes":writes},token=self.token)

    def delete_test_record(self, collection, key):
        # Cleanup only uses IDs created and owned by this run's integration tests.
        if not key.startswith("test-"):
            raise ValueError("Only test document IDs can be removed here.")
        self.endpoint.request("DELETE",f"{API}/{self.doc_path(collection,key)}",token=self.token,allowed=(200,404))


def seed(root, config, *, verified=False, report=print):
    if not verified:
        validate(root)
    client = Firestore(config)
    stats = {}
    for collection in COUNTS:
        baseline = read_collection(root,collection)
        existing = client.all(collection)
        created = set()
        for attempt in range(4):
            pending = [key for key in baseline if key not in existing and key not in created]
            if not pending:
                break
            try:
                for index in range(0,len(pending),75):
                    batch = {key:baseline[key] for key in pending[index:index+75]}
                    client.create_many(collection,batch)
                    created.update(batch)
                break
            except EmulatorError as error:
                if error.status not in {400,409,412}:
                    raise
                refreshed = client.all(collection)
                if not (refreshed.keys() & set(pending) - created):
                    raise
                existing = refreshed
                if attempt == 3:
                    raise
        current = client.all(collection)
        missing = baseline.keys() - current.keys()
        mismatched = [key for key in created if current.get(key) != baseline[key]]
        if missing or mismatched:
            raise ValueError(f"{collection}: read-back failed. Missing {sorted(missing)}, changed new records {sorted(mismatched)}.")
        count = len(baseline)
        changed = sum(current[key] != value for key,value in baseline.items())
        stats[collection] = {"expected":count,"created":len(created),"verified_ids":count,
                             "preserved_changed":changed,"additional":len(current)-count}
        report(f"{collection}: created {len(created)}, read back {count}, preserved changed {changed}, additional {len(current)-count}.")
    return stats


def main():
    options = parser(__doc__)
    options.add_argument("--dry-run", action="store_true", help="Validate fixtures and settings without network requests.")
    args = options.parse_args()
    config = LocalConfig.from_env()
    validate(args.output)
    if args.dry_run:
        print(f"Dry run: validated {sum(COUNTS.values())} records for {PROJECT}; no emulator requests made.")
        return
    stats = seed(args.output,config,verified=True)
    print(f"Read back {sum(s['verified_ids'] for s in stats.values())} fixture IDs across {len(stats)} collections.")


if __name__ == "__main__":
    run(main)
