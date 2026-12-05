import pytest

from local_emulators import Endpoint, LocalConfig

CONFIG = {"FIREBASE_PROJECT_ID":"demo-bhashakarya","APP_MODE":"local",
          "FIRESTORE_EMULATOR_HOST":"127.0.0.1:8080","FIREBASE_AUTH_EMULATOR_HOST":"127.0.0.1:9099"}


@pytest.mark.parametrize(("name","value"), [
    ("FIRESTORE_EMULATOR_HOST",""),
    ("FIREBASE_AUTH_EMULATOR_HOST",""),
    ("FIREBASE_PROJECT_ID","production"),
    ("GOOGLE_CLOUD_PROJECT","production"),
    ("GCLOUD_PROJECT","production"),
    ("FIRESTORE_EMULATOR_HOST","firestore.googleapis.com:443"),
    ("FIRESTORE_EMULATOR_HOST","localhost:9099"),
    ("FIRESTORE_EMULATOR_HOST","http://127.0.0.1:8080"),
    ("FIREBASE_AUTH_EMULATOR_HOST","identitytoolkit.googleapis.com:443"),
    ("FIREBASE_AUTH_EMULATOR_HOST","localhost.evil.example:9099"),
    ("FIREBASE_AUTH_EMULATOR_HOST","127.0.0.1:9099@evil.example"),
    ("APP_ENV","production"),
    ("DATABASE_PROVIDER","firestore_cloud"),
    ("KNOWLEDGE_PROVIDER","discovery_engine"),
    ("AI_PROVIDER","gemini_live"),
    ("VITE_FIREBASE_AUTH_DOMAIN","production.firebaseapp.com"),
    ("VITE_FIREBASE_AUTH_EMULATOR_URL","https://production.firebaseapp.com"),
    ("GOOGLE_APPLICATION_CREDENTIALS","service-account.json"),
    ("GCP_PROJECT_ID","production"),
    ("FIREBASE_CONFIG",'{"projectId":"production"}'),
])
def test_rejects_unsafe_config(name,value):
    with pytest.raises(ValueError,match=name):
        LocalConfig.from_env({**CONFIG,name:value})


def test_loopback_config_is_canonical():
    config = LocalConfig.from_env({**CONFIG,"FIREBASE_AUTH_EMULATOR_HOST":"localhost:9099"})
    assert config.auth == Endpoint(9099)
    assert config.firestore == Endpoint(8080)


def test_transport_rejects_absolute_urls():
    for url in ("https://example.com","//example.com"):
        with pytest.raises(ValueError,match="relative"):
            Endpoint(8080).request("GET",url)
