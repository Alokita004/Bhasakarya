"""Validate deployment settings before constructing any provider."""
import os
import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from dotenv import dotenv_values
from pydantic import BaseModel, Field, SecretStr, field_validator

from scripts.local_emulators import LocalConfig

ROOT = Path(__file__).resolve().parents[2]
CLOUD_PROJECT = "bhashakarya-hackathon"
RECORDING_VOICE_UID = "demo-a-01"
JUDGE_VOICE_UID = "judge-a-01"
HOSTING_ORIGINS = frozenset(f"https://{CLOUD_PROJECT}.{domain}" for domain in ("web.app", "firebaseapp.com"))
EMULATOR_VARIABLES = ("FIRESTORE_EMULATOR_HOST", "FIREBASE_AUTH_EMULATOR_HOST", "VITE_FIREBASE_AUTH_EMULATOR_URL")


class Settings(BaseModel):
    mode: Literal["local", "cloud"] = "local"
    public_mock: bool = False
    voice_cloud_trial: Literal["off", "admission", "live"] = "off"
    name: str = "BhashaKarya"
    project: str
    google_cloud_project: str | None = None
    firestore_host: str | None = None
    auth_host: str | None = None
    database_provider: Literal["firestore_emulator", "firestore", "firestore_cloud"] = "firestore_emulator"
    auth_provider: Literal["firebase_emulator", "firebase_cloud"] = "firebase_emulator"
    knowledge_provider: Literal["local_files", "local", "discovery_engine"] = "local_files"
    ai_provider: Literal["mock", "gemini_live"] = "mock"
    agent_provider: Literal["mock", "gemini_live"] = "mock"
    gemini_api_key: SecretStr | None = Field(default=None, exclude=True, repr=False)
    knowledge_path: Path = ROOT / "datasets/knowledge"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    origins: tuple[str, ...] = ("http://127.0.0.1:5173",)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    inventory_max_age_hours: int = Field(default=72, ge=1, le=336)
    gemini_model: str | None = None
    gemini_location: str | None = None
    enterprise_data_store: str | None = None
    enterprise_search_application: str | None = None
    cmms_url: str | None = None
    inventory_api_url: str | None = None

    @property
    def public_gateway(self):
        return self.public_mock or self.voice_cloud_trial == "live"

    def voice_allowed(self, uid):
        if self.mode == "local":
            return True
        return (self.voice_cloud_trial == "admission" and uid in {"demo-a-01", "demo-a-04"}
                or self.voice_cloud_trial == "live" and uid in {RECORDING_VOICE_UID, JUDGE_VOICE_UID})

    @field_validator("origins")
    @classmethod
    def explicit_origins(cls, values):
        if not values:
            raise ValueError("Configure at least one frontend origin")
        for origin in values:
            url = urlsplit(origin)
            if url.scheme not in {"http", "https"} or not url.hostname or url.netloc != origin.split("://", 1)[-1] or url.username or "*" in origin:
                raise ValueError("Frontend origins must be exact HTTP(S) origins")
        return values

    @classmethod
    def from_env(cls, env=None):
        if env is None:
            config_file = os.getenv("BHASHA_CONFIG_FILE")
            if config_file:
                path = Path(config_file)
                if not path.is_file():
                    raise ValueError("The explicit configuration file does not exist")
                file_values = dotenv_values(path)
            elif "cloud" in (os.getenv("APP_MODE"), os.getenv("APP_ENV")):
                file_values = {}
            else:
                file_values = dotenv_values(ROOT / ".env")
            values = {**file_values, **os.environ}
            configured_cloud = any(source.get(name) == "cloud" for source in (file_values, values)
                                   for name in ("APP_MODE", "APP_ENV"))
            if configured_cloud and file_values.get("GEMINI_API_KEY"):
                raise ValueError("Cloud Gemini credentials must be injected into the process environment")
        else:
            values = dict(env)
        mode = values.get("APP_ENV") or values.get("APP_MODE") or "local"
        if any(values.get(name) not in (None, "", mode) for name in ("APP_ENV", "APP_MODE")):
            raise ValueError("APP_ENV and APP_MODE disagree")
        if mode == "local":
            LocalConfig.from_env(values)
            for name in ("CMMS_API_URL", "INVENTORY_API_URL"):
                if values.get(name):
                    raise ValueError(f"Unset {name} in local mode")
        elif mode == "cloud":
            if any(values.get(name) for name in EMULATOR_VARIABLES):
                raise ValueError("Cloud mode rejects emulator settings")
            if any(values.get(name) != CLOUD_PROJECT for name in
                   ("FIREBASE_PROJECT_ID", "GOOGLE_CLOUD_PROJECT", "GCP_PROJECT_ID")):
                raise ValueError("Cloud mode requires matching approved project settings")
            if values.get("DATABASE_PROVIDER") != "firestore_cloud" or values.get("AUTH_PROVIDER") != "firebase_cloud":
                raise ValueError("Cloud mode requires explicit cloud providers")
            if values.get("K_SERVICE") and any(values.get(name) for name in
                                                ("GOOGLE_APPLICATION_CREDENTIALS", "CLOUDSDK_CONFIG", "BHASHA_CONFIG_FILE")):
                raise ValueError("Cloud Run requires attached identity and process configuration")
        mapping = {
            "project":"FIREBASE_PROJECT_ID","name":"APP_NAME","google_cloud_project":"GOOGLE_CLOUD_PROJECT",
            "public_mock":"APP_PUBLIC_MOCK", "voice_cloud_trial":"VOICE_CLOUD_TRIAL",
            "firestore_host":"FIRESTORE_EMULATOR_HOST","auth_host":"FIREBASE_AUTH_EMULATOR_HOST",
            "database_provider":"DATABASE_PROVIDER","auth_provider":"AUTH_PROVIDER","knowledge_provider":"KNOWLEDGE_PROVIDER",
            "ai_provider":"AI_PROVIDER","agent_provider":"AGENT_PROVIDER","host":"BACKEND_HOST","port":"BACKEND_PORT","log_level":"LOG_LEVEL",
            "inventory_max_age_hours":"INVENTORY_MAX_AGE_HOURS","gemini_model":"GEMINI_MODEL","gemini_location":"GEMINI_LOCATION",
            "enterprise_data_store":"GEMINI_ENTERPRISE_DATA_STORE","enterprise_search_application":"GEMINI_ENTERPRISE_SEARCH_APPLICATION",
            "cmms_url":"CMMS_API_URL","inventory_api_url":"INVENTORY_API_URL",
        }
        fields = {field:values[key] for field,key in mapping.items() if values.get(key)}
        if mode == "cloud" and values.get("PORT"):
            fields["port"] = values["PORT"]
        path = values.get("LOCAL_KNOWLEDGE_PATH") or values.get("LOCAL_KNOWLEDGE_DIR")
        if path:
            fields["knowledge_path"] = (ROOT / path).resolve()
        origins = values.get("FRONTEND_ORIGINS") or values.get("FRONTEND_URL")
        if origins:
            fields["origins"] = tuple(value.strip() for value in origins.split(",") if value.strip())
        settings = cls(mode=mode, **fields)
        if settings.public_mock and (mode != "cloud" or values.get("AGENT_PROVIDER") != "mock"):
            raise ValueError("The public deployment requires explicit mock AI in cloud mode")
        if mode != "cloud" and settings.voice_cloud_trial != "off":
            raise ValueError("Voice cloud trial requires cloud mode")
        if settings.agent_provider == "gemini_live":
            key = (values.get("GEMINI_API_KEY") or "").strip()
            if (not key or key.casefold().startswith(("your_", "replace_", "paste_"))
                    or any(character.isspace() for character in key)):
                raise ValueError("Gemini Live requires a valid GEMINI_API_KEY configuration")
            if settings.gemini_model and not re.fullmatch(r"(?:models/)?gemini-[a-z0-9][a-z0-9.-]{0,79}", settings.gemini_model):
                raise ValueError("GEMINI_MODEL must be a Gemini Developer API model identifier")
            settings.gemini_api_key = SecretStr(key)
        if mode == "cloud":
            settings.validate_cloud()
        if mode == "local" and settings.host not in {"127.0.0.1", "localhost"}:
            raise ValueError("Local backend must bind to loopback")
        return settings

    def validate_cloud(self):
        if (self.mode != "cloud" or self.project != CLOUD_PROJECT or self.google_cloud_project != CLOUD_PROJECT
                or self.database_provider != "firestore_cloud" or self.auth_provider != "firebase_cloud"):
            raise ValueError("Managed providers require the approved cloud project and explicit cloud mode")
        if self.firestore_host or self.auth_host or any(os.getenv(key) for key in EMULATOR_VARIABLES):
            raise ValueError("Cloud mode rejects emulator settings")
        if self.knowledge_provider != "local_files" or self.ai_provider != "mock" or self.cmms_url or self.inventory_api_url:
            raise ValueError("Cloud mode requires bundled knowledge and Firestore business services")
        if self.agent_provider == "gemini_live" and (not self.gemini_api_key or self.voice_cloud_trial != "live"
                or self.gemini_model != "gemini-4-live" or self.public_mock):
            raise ValueError("Cloud Gemini Live requires the bounded trial, pinned model and injected credential")
        if self.voice_cloud_trial == "live" and self.agent_provider != "gemini_live":
            raise ValueError("The live trial requires the Gemini Live provider")
        if self.voice_cloud_trial == "admission" and (not self.public_mock or self.agent_provider != "mock"):
            raise ValueError("Admission verification requires the hardened mock provider")
        if self.public_gateway and not set(self.origins) <= HOSTING_ORIGINS:
            raise ValueError("The public gateway requires approved Firebase Hosting origins")
        if any(urlsplit(origin).scheme != "https" or urlsplit(origin).hostname in {"localhost", "127.0.0.1", "::1"}
               for origin in self.origins):
            raise ValueError("Cloud mode requires explicit HTTPS frontend origins")

    def activate_local(self):
        if self.mode != "local":
            raise ValueError("Cloud runtime requires a later integration phase")
        LocalConfig.from_env({
            "FIREBASE_PROJECT_ID":self.project,
            "FIRESTORE_EMULATOR_HOST":self.firestore_host,
            "FIREBASE_AUTH_EMULATOR_HOST":self.auth_host,
            "DATABASE_PROVIDER":self.database_provider,
            "AUTH_PROVIDER":self.auth_provider,
            "KNOWLEDGE_PROVIDER":self.knowledge_provider,
            "AI_PROVIDER":self.ai_provider,
        })
        for name, expected in (("FIRESTORE_EMULATOR_HOST","127.0.0.1:8080"),("FIREBASE_AUTH_EMULATOR_HOST","127.0.0.1:9099")):
            existing = os.getenv(name)
            if existing and existing not in {expected, expected.replace("127.0.0.1","localhost")}:
                raise ValueError(f"Unsafe inherited {name}")
            os.environ[name] = expected
