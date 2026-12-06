import pytest

from backend.app.config import CLOUD_PROJECT, EMULATOR_VARIABLES, Settings
from backend.app.errors import Problem
from backend.app.security.identity import load_actor


CLOUD = {
    "APP_MODE": "cloud",
    "APP_ENV": "cloud",
    "FIREBASE_PROJECT_ID": CLOUD_PROJECT,
    "GCP_PROJECT_ID": CLOUD_PROJECT,
    "GOOGLE_CLOUD_PROJECT": CLOUD_PROJECT,
    "DATABASE_PROVIDER": "firestore_cloud",
    "AUTH_PROVIDER": "firebase_cloud",
    "FRONTEND_ORIGINS": "https://bhashakarya-hackathon.web.app",
}


def test_managed_cloud_configuration(monkeypatch):
    for key in EMULATOR_VARIABLES:
        monkeypatch.delenv(key, raising=False)
    settings = Settings.from_env({**CLOUD, "PORT": "8080"})
    assert settings.project == CLOUD_PROJECT and settings.port == 8080
    with pytest.raises(ValueError):
        settings.activate_local()


@pytest.mark.parametrize("overrides", [
    {"FIRESTORE_EMULATOR_HOST": "127.0.0.1:8080"},
    {"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099"},
    {"VITE_FIREBASE_AUTH_EMULATOR_URL": "http://127.0.0.1:9099"},
    {"FIREBASE_PROJECT_ID": "demo-bhashakarya"},
    {"GOOGLE_CLOUD_PROJECT": "unrelated-project"},
    {"APP_ENV": "local"},
    {"AUTH_PROVIDER": "firebase_emulator"},
    {"FRONTEND_ORIGINS": "https://127.0.0.1"},
    {"AGENT_PROVIDER": "gemini_live", "GEMINI_API_KEY": ""},
    {"K_SERVICE": "bhashakarya-api", "GOOGLE_APPLICATION_CREDENTIALS": "/tmp/developer-adc.json"},
    {"K_SERVICE": "bhashakarya-api", "CLOUDSDK_CONFIG": "/tmp/developer-config"},
])
def test_managed_cloud_fails_closed(overrides):
    with pytest.raises(ValueError):
        Settings.from_env({**CLOUD, **overrides})


def test_cloud_secret_is_loaded_without_serializing(monkeypatch):
    for key in EMULATOR_VARIABLES:
        monkeypatch.delenv(key, raising=False)
    key = "test-injected-value"
    settings = Settings.from_env({
        **CLOUD, "AGENT_PROVIDER": "gemini_live", "GEMINI_API_KEY": key,
        "GEMINI_MODEL": "gemini-4-live", "VOICE_CLOUD_TRIAL": "live", "K_SERVICE": "bhashakarya-api",
    })
    assert settings.gemini_api_key.get_secret_value() == key
    assert key not in repr(settings)
    assert "gemini_api_key" not in settings.model_dump()


def test_cloud_rejects_file_based_gemini_credential(tmp_path, monkeypatch):
    config = tmp_path / "cloud.env"
    config.write_text("APP_MODE=cloud\nGEMINI_API_KEY=file-only-placeholder\n")
    monkeypatch.setenv("BHASHA_CONFIG_FILE", str(config))
    with pytest.raises(ValueError, match="injected into the process"):
        Settings.from_env()


def test_inactive_employee_cannot_be_loaded():
    class Reader:
        def get(self, collection, uid):
            assert collection == "employees"
            return {"auth_uid": uid, "active": False, "role": "administrator", "plant_ids": ["plant-a"]}

    with pytest.raises(Problem) as denied:
        load_actor(Reader(), "demo-disabled")
    assert denied.value.status == 403
