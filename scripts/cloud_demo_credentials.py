"""Store demo passwords encrypted for the current Windows user with DPAPI."""
import os
import secrets
import subprocess
from pathlib import Path

from dataset_common import ROOT

VAULT = ROOT / ".tools" / "cloud-demo-credentials"
POWERSHELL = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"


def protect(value, *, decrypt=False):
    if os.name != "nt":
        raise ValueError("Cloud demo credential storage requires Windows DPAPI.")
    script = (
        "$sealed = [Console]::In.ReadToEnd(); "
        "[Console]::Write([Net.NetworkCredential]::new('',(ConvertTo-SecureString $sealed)).Password)"
        if decrypt else
        "$clear = [Console]::In.ReadToEnd(); "
        "[Console]::Write((ConvertTo-SecureString $clear -AsPlainText -Force | ConvertFrom-SecureString))"
    )
    result = subprocess.run(
        [str(POWERSHELL), "-NoProfile", "-NonInteractive", "-Command", script],
        input=value, text=True, capture_output=True, check=False,
    )
    if result.returncode != 0 or len(result.stdout) < 20:
        raise ValueError("DPAPI operation failed. No credential was printed.")
    return result.stdout


def demo_password(uid, *, create=False):
    file = VAULT / f"{uid}.dpapi"
    if create and not file.exists():
        VAULT.mkdir(parents=True, exist_ok=True)
        password = secrets.token_urlsafe(32)
        sealed = protect(password)
        try:
            with file.open("x", encoding="ascii") as stream:
                stream.write(sealed)
        except FileExistsError:
            pass
        else:
            return password
    if not file.is_file():
        raise ValueError("No locally stored cloud password for this UID. Existing accounts were preserved.")
    return protect(file.read_text(encoding="ascii"), decrypt=True)
