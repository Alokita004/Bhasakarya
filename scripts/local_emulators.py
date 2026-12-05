"""Fail-closed localhost configuration and direct emulator transport."""
import json
import os
from dataclasses import dataclass
from http.client import HTTPConnection

if __package__:
    from .dataset_common import run
else:
    from dataset_common import run

PROJECT = "demo-bhashakarya"
CLOUD_FIELDS = ("GCP_PROJECT_ID", "GEMINI_MODEL", "GEMINI_LOCATION", "CLOUD_STORAGE_BUCKET",
                "GEMINI_ENTERPRISE_DATA_STORE", "GEMINI_ENTERPRISE_SEARCH_APPLICATION",
                "GOOGLE_APPLICATION_CREDENTIALS", "FIREBASE_TOKEN", "GOOGLE_OAUTH_ACCESS_TOKEN",
                "FIREBASE_CONFIG")
PROJECT_FIELDS = ("GOOGLE_CLOUD_PROJECT", "GCLOUD_PROJECT", "GOOGLE_CLOUD_QUOTA_PROJECT",
                  "VITE_FIREBASE_PROJECT_ID")
LOCAL_SETTINGS = {
    "APP_MODE": {"local"}, "APP_ENV": {"local"}, "VITE_APP_MODE": {"local"},
    "DATABASE_PROVIDER": {"firestore_emulator", "firestore"},
    "AUTH_PROVIDER": {"firebase_emulator"}, "KNOWLEDGE_PROVIDER": {"local_files", "local"},
    "AI_PROVIDER": {"mock"}, "CMMS_PROVIDER": {"firestore"}, "INVENTORY_PROVIDER": {"firestore"},
    "VITE_FIREBASE_AUTH_EMULATOR_URL": {"http://127.0.0.1:9099", "http://localhost:9099"},
}


@dataclass(frozen=True)
class Endpoint:
    port: int

    def request(self, method, path, data=None, *, token=None, allowed=(200,)):
        if not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):
            raise ValueError("Expected a relative emulator request path.")
        # HTTPConnection opens a numeric loopback socket directly. It does not use proxies or follow redirects.
        connection = HTTPConnection("127.0.0.1", self.port, timeout=15)
        headers = {"Accept":"application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = "Bearer " + token
        try:
            connection.request(method,path,json.dumps(data) if data is not None else None,headers)
            response = connection.getresponse()
            raw = response.read()
            try:
                body = json.loads(raw) if raw else {}
            except (ValueError, UnicodeError) as error:
                raise ValueError(f"Expected JSON from localhost:{self.port} (HTTP {response.status}).") from error
            if response.status not in allowed:
                detail = body.get("error",{}) if isinstance(body,dict) else {}
                raise EmulatorError(response.status, detail.get("status") or detail.get("message") or "REQUEST_FAILED")
            return response.status, body
        except OSError as error:
            raise ValueError(f"Could not reach the emulator on 127.0.0.1:{self.port}: {error}") from error
        finally:
            connection.close()


class EmulatorError(ValueError):
    def __init__(self, status, code):
        self.status = status
        self.code = code
        super().__init__(f"Emulator HTTP {status}: {code}")


@dataclass(frozen=True)
class LocalConfig:
    firestore: Endpoint
    auth: Endpoint

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        if env.get("FIREBASE_PROJECT_ID") != PROJECT:
            raise ValueError(f"FIREBASE_PROJECT_ID must be {PROJECT}.")
        for name in PROJECT_FIELDS:
            if env.get(name) and env[name] != PROJECT:
                raise ValueError(f"{name} must match {PROJECT}.")
        for name in CLOUD_FIELDS:
            if env.get(name):
                raise ValueError(f"Unset {name} for local emulator seeding.")
        for name, values in LOCAL_SETTINGS.items():
            if env.get(name) and env[name] not in values:
                raise ValueError(f"{name} has an unsafe local value.")
        if env.get("VITE_FIREBASE_AUTH_DOMAIN") not in (None, "", "localhost", "127.0.0.1"):
            raise ValueError("VITE_FIREBASE_AUTH_DOMAIN must be blank or loopback for local execution.")
        for name, port in (("FIRESTORE_EMULATOR_HOST",8080),("FIREBASE_AUTH_EMULATOR_HOST",9099)):
            if env.get(name) not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
                raise ValueError(f"{name} must point to the local emulator at 127.0.0.1:{port}.")
        return cls(Endpoint(8080), Endpoint(9099))


def main():
    LocalConfig.from_env()
    print("Verified isolated demo-bhashakarya emulator configuration.")


if __name__ == "__main__":
    run(main)
