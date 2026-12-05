"""Create matching synthetic users in the local Authentication emulator."""
import os

from dataset_common import parser, read_collection, run
from local_emulators import EmulatorError, LocalConfig, PROJECT
from validate_dataset import validate

ADMIN = f"/identitytoolkit.googleapis.com/v1/projects/{PROJECT}/accounts"
CLIENT = "/identitytoolkit.googleapis.com/v1/accounts"
DEMO_KEY = "demo-emulator-key"


def demo_password():
    value = os.environ.get("BHASHA_DEMO_PASSWORD","")
    if len(value) < 12:
        raise ValueError("Set BHASHA_DEMO_PASSWORD to a local-only password of at least 12 characters.")
    return value


class Auth:
    def __init__(self, config):
        self.endpoint = config.auth

    def lookup(self, *, uids=None, emails=None):
        params = {}
        if uids is not None:
            params["localId"] = uids
        if emails is not None:
            params["email"] = emails
        if not params:
            raise ValueError("Auth lookup requires UIDs or email addresses.")
        _, response = self.endpoint.request("POST",ADMIN+":lookup",params,token="owner")
        return {row["localId"]:row for row in response.get("users",[])}

    def create(self, uid, employee, password):
        self.endpoint.request("POST",ADMIN,{"localId":uid,"email":employee["email"],
                              "displayName":employee["display_name"],"password":password,
                              "emailVerified":True,"disabled":not employee["active"]},token="owner")

    def sign_in(self, email, password):
        _, response = self.endpoint.request("POST",CLIENT+f":signInWithPassword?key={DEMO_KEY}",
            {"email":email,"password":password,"returnSecureToken":True})
        return response

    def verify_token(self, token):
        _, response = self.endpoint.request("POST",CLIENT+f":lookup?key={DEMO_KEY}",{"idToken":token})
        users = response.get("users",[])
        if len(users) != 1:
            raise ValueError("Expected exactly one user for the emulator ID token.")
        return users[0]


def check_match(uid, employee, account):
    enabled = not account.get("disabled", False)
    if (account.get("localId") != uid or account.get("email") != employee["email"]
            or enabled != employee["active"]):
        raise ValueError(f"Auth UID, email or active-state conflict for {uid}. Existing account preserved.")


def seed(root, config, *, verified=False):
    if not verified:
        validate(root)
    employees = read_collection(root,"employees")
    auth = Auth(config)
    existing = auth.lookup(uids=list(employees))
    emails = auth.lookup(emails=[row["email"] for row in employees.values()])
    expected_uids = {row["email"]:uid for uid,row in employees.items()}
    for uid, account in emails.items():
        if expected_uids[account["email"]] != uid:
            raise ValueError(f"Demo email is already in use by a different UID: {account['email']}. Existing account preserved.")
    for uid, account in existing.items():
        check_match(uid,employees[uid],account)
    missing = employees.keys() - existing.keys()
    created = 0
    if missing:
        password = demo_password()
        for uid in sorted(missing):
            try:
                auth.create(uid,employees[uid],password)
                created += 1
            except EmulatorError as error:
                if error.code not in {"DUPLICATE_LOCAL_ID","EMAIL_EXISTS"}:
                    raise
                account = auth.lookup(uids=[uid]).get(uid)
                if not account:
                    raise
                check_match(uid,employees[uid],account)
    verified_users = auth.lookup(uids=list(employees))
    for uid, employee in employees.items():
        check_match(uid,employee,verified_users.get(uid,{}))
    return {"created":created,"verified":len(verified_users),"preserved":len(verified_users)-created,
            "disabled":sum(bool(row.get("disabled")) for row in verified_users.values())}


def main():
    options = parser(__doc__)
    options.add_argument("--dry-run",action="store_true",help="Validate employee manifests and settings without network requests.")
    args = options.parse_args()
    config = LocalConfig.from_env()
    validate(args.output)
    if args.dry_run:
        print(f"Dry run: {len(read_collection(args.output,'employees'))} demo Auth identities; no emulator requests made.")
        return
    result = seed(args.output,config,verified=True)
    print(f"Auth: created {result['created']}, preserved {result['preserved']}, verified {result['verified']}, "
          f"disabled {result['disabled']}.")


if __name__ == "__main__":
    run(main)
