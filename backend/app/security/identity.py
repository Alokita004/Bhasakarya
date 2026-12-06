"""Firebase Auth identity and plant policy."""
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

import firebase_admin
from firebase_admin import auth, credentials
from firebase_admin import exceptions as firebase_exceptions
from google.auth.credentials import AnonymousCredentials

from scripts.local_emulators import EmulatorError, Endpoint

from ..errors import Problem, missing, unavailable

ROLES = {"technician", "supervisor", "administrator"}


@dataclass(frozen=True)
class Actor:
    uid: str
    display_name: str
    role: str
    plant_ids: tuple[str, ...]

    def require_plant(self, plant_id):
        if plant_id not in self.plant_ids:
            raise Problem(403, "PLANT_SCOPE_REQUIRED", "This plant is outside your assigned scope.")

    def require_supervisor(self):
        if self.role != "supervisor":
            raise Problem(403, "FORBIDDEN", "A supervisor must review this action.")

    def can_view(self, row, owner_field):
        return row["plant_id"] in self.plant_ids and (row[owner_field] == self.uid or self.role != "technician")

    def require_visible(self, row, owner_field):
        if not self.can_view(row, owner_field):
            raise missing()


def load_actor(reader, uid):
    employee = reader.get("employees", uid)
    if (not employee or employee.get("active") is not True or employee.get("role") not in ROLES
            or employee.get("auth_uid", uid) != uid):
        raise Problem(403, "FORBIDDEN", "An active employee profile is required.")
    return Actor(uid, employee["display_name"], employee["role"], tuple(employee["plant_ids"]))


class EmulatorCredentials(credentials.Base):
    def get_credential(self):
        return AnonymousCredentials()


class FirebaseIdentity:
    def __init__(self, settings):
        self.project = settings.project
        if settings.mode == "cloud":
            settings.validate_cloud()
            credential = credentials.ApplicationDefault()
            self.endpoint = None
        else:
            settings.activate_local()
            credential = EmulatorCredentials()
            self.endpoint = Endpoint(9099)
        options = {"projectId": self.project}
        if settings.public_gateway:
            options["httpTimeout"] = 5
        self.app = firebase_admin.initialize_app(credential, options, name=uuid4().hex)

    def ping(self):
        try:
            if self.endpoint is None:
                auth.list_users(max_results=1, app=self.app)
            else:
                self.endpoint.request("GET", f"/emulator/v1/projects/{self.project}/config")
        except (ValueError, firebase_exceptions.FirebaseError) as error:
            raise unavailable() from error

    def close(self):
        firebase_admin.delete_app(self.app)

    def verify(self, token):
        try:
            claims = auth.verify_id_token(token, app=self.app, check_revoked=self.endpoint is None)
        except auth.ExpiredIdTokenError as error:
            raise Problem(401, "TOKEN_EXPIRED", "The session token has expired.") from error
        except (auth.InvalidIdTokenError, auth.RevokedIdTokenError, auth.UserDisabledError,
                auth.UserNotFoundError, ValueError) as error:
            raise Problem(401, "INVALID_TOKEN", "A valid Firebase ID token is required.") from error
        except firebase_exceptions.FirebaseError as error:
            raise unavailable() from error
        if claims.get("aud") != self.project or claims.get("iss") != f"https://securetoken.google.com/{self.project}":
            raise Problem(401, "INVALID_TOKEN", "The token belongs to a different project.")
        uid = claims.get("uid")
        if not isinstance(claims.get("exp"), (int,float)) or claims["exp"] <= datetime.now(timezone.utc).timestamp():
            raise Problem(401, "TOKEN_EXPIRED", "The session token has expired.")
        if self.endpoint is None:
            return uid
        try:
            _, result = self.endpoint.request("POST",
                "/identitytoolkit.googleapis.com/v1/accounts:lookup?key=demo-emulator-key",
                {"idToken":token})
        except EmulatorError as error:
            if error.status < 500:
                raise Problem(401, "INVALID_TOKEN", "The session token is invalid or revoked.") from error
            raise unavailable() from error
        except ValueError as error:
            raise unavailable() from error
        users = result.get("users", [])
        if len(users) != 1 or users[0].get("localId") != uid or users[0].get("disabled"):
            raise Problem(401, "INVALID_TOKEN", "The session token is invalid or revoked.")
        return uid
