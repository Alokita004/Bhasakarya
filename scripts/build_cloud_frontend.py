"""Build and scan the approved Firebase Hosting frontend without exposing credentials."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from dotenv import dotenv_values

PROJECT = "bhashakarya-hackathon"
APP = "1:13979720422:web:00eadf9767bbb4f442b927"
BACKEND = "https://bhashakarya-api-5nxaxf5zsa-el.a.run.app"
ROOT = Path(__file__).resolve().parents[1]


def main():
    cli = shutil.which("firebase.cmd") or str(Path(os.environ["APPDATA"]) / "npm/firebase.cmd")
    result = subprocess.run(
        [cli, "apps:sdkconfig", "WEB", APP, "--project", PROJECT, "--json"],
        cwd=ROOT, capture_output=True, text=True, timeout=45,
    )
    if result.returncode:
        raise ValueError("Firebase CLI could not retrieve the registered Web SDK configuration.")
    sdk = json.loads(result.stdout)["result"]["sdkConfig"]
    if sdk["projectId"] != PROJECT or sdk["appId"] != APP or sdk["authDomain"] != f"{PROJECT}.firebaseapp.com":
        raise ValueError("Unexpected Firebase Web app configuration.")
    env = {key: value for key, value in os.environ.items() if not key.startswith("VITE_")}
    env.update(VITE_APP_MODE="cloud", VITE_FIREBASE_PROJECT_ID=PROJECT, VITE_FIREBASE_APP_ID=APP,
               VITE_FIREBASE_AUTH_DOMAIN=sdk["authDomain"], VITE_FIREBASE_API_KEY=sdk["apiKey"],
               VITE_BACKEND_URL=BACKEND)
    source = ROOT / "frontend"
    stage = ROOT / ".tools/p0112-frontend"
    stage.mkdir(parents=True, exist_ok=True)
    for filename in ("package.json", "package-lock.json", "index.html", "vite.config.ts", "tsconfig.json",
                     "playwright.hosting.config.ts"):
        shutil.copyfile(source / filename, stage / filename)
    for directory in ("src", "public", "hosted-e2e"):
        shutil.copytree(source / directory, stage / directory, dirs_exist_ok=True)
    for command in (["npm.cmd", "ci", "--no-audit", "--no-fund", "--prefer-offline"],
                    ["npm.cmd", "run", "build", "--", "--mode", "cloud", "--outDir", "dist-cloud"]):
        subprocess.run(command, cwd=stage, env=env, check=True)
    dist = stage / "dist-cloud"
    known = [(dotenv_values(ROOT / ".env", interpolate=False).get("GEMINI_API_KEY") or "").encode()]
    password_file = ROOT / ".tools/demo-password.txt"
    if password_file.is_file():
        known.append(password_file.read_bytes().strip())
    key = sdk["apiKey"].encode()
    required = {value.encode(): False for value in (PROJECT, APP, BACKEND, "/api/v1/ws/voice", sdk["apiKey"])}
    forbidden = [b"http://127.0.0.1:8000", b"http://127.0.0.1:9099", b"http://localhost:8000",
                 b"http://localhost:9099", b"demo-emulator-key", b"demo-bhashakarya", b"BEGIN PRIVATE KEY"]
    scan = Path(tempfile.mkdtemp(prefix="p0112-assets-", dir=ROOT / ".tools"))
    count = 0
    for file in dist.rglob("*"):
        if not file.is_file():
            continue
        count += 1
        data = file.read_bytes()
        if file.suffix not in {".js", ".css", ".html", ".woff2", ".woff"}:
            raise ValueError("Unexpected content type in Hosting bundle.")
        if any(secret and secret in data for secret in [*known, *forbidden]):
            raise ValueError("The Hosting bundle contains a forbidden credential or emulator setting.")
        for value in required:
            required[value] |= value in data
        target = scan / file.relative_to(dist)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data.replace(key, b"[approved Firebase client key]"))
    if not all(required.values()):
        raise ValueError("The Hosting bundle does not contain all required cloud configuration.")
    leak = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WinGet/Packages/Gitleaks.Gitleaks_Microsoft.Winget.Source_8wekyb3d8bbwe/gitleaks.exe"
    subprocess.run([str(leak), "dir", str(scan), "--redact=100", "--no-banner"], check=True)
    print(f"Firebase SDK config matched. Verified and scanned {count} production assets.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as failure:
        raise SystemExit(f"Cloud frontend preparation failed: {type(failure).__name__}") from None
