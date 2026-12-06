"""Run hosted Edge checks with demo passwords available only to the test subprocess."""
import argparse
import os
import subprocess
import sys

from cloud_demo_credentials import demo_password
from dataset_common import ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grep", help="Run only hosted tests with matching names.")
    args = parser.parse_args()
    roles = {"TECHNICIAN": "demo-a-01", "SUPERVISOR": "demo-a-04", "ADMINISTRATOR": "demo-a-05"}
    env = os.environ.copy()
    values = {f"BK_HOSTING_{role}": demo_password(uid) for role, uid in roles.items()}
    command = ["npm.cmd", "exec", "--", "playwright", "test", "--config", "playwright.hosting.config.ts",
               "--output", "../p0112-browser"]
    if args.grep:
        command += ["--grep", args.grep]
    result = subprocess.run(
        command,
        cwd=ROOT / ".tools/p0112-frontend", env={**env, **values}, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=250,
    )
    output = result.stdout + result.stderr
    for password in values.values():
        output = output.replace(password, "[redacted]")
    # Playwright prints the exact UI assertion failure, never the login payload.
    sys.stdout.buffer.write(output.encode("utf-8"))
    return result.returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Hosted browser test failed: {type(error).__name__}") from None
