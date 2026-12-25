"""Runs Gitleaks and prints masked findings. Only the standard library is used.

Exit code 0 means the scan finished, with or without findings. Anything else
means the scanner itself failed. The engine's own output is never printed,
because the container's output is what gets stored.
"""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from converter import MAX_FINDINGS, convert, engine_version

REPORT = "/tmp/report.json"


def main() -> int:
    env = {
        **os.environ,
        "HOME": "/tmp",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "safe.directory",
        "GIT_CONFIG_VALUE_0": "/src",
    }
    command = [
        "gitleaks",
        "git",
        "/src",
        "--config",
        "/app/gitleaks.toml",
        "--redact",
        # A comment in the repository must not be able to hide a secret.
        "--ignore-gitleaks-allow",
        "--report-format",
        "json",
        "--report-path",
        REPORT,
        "--exit-code",
        "0",
        "--no-banner",
        "--log-level",
        "error",
    ]
    done = subprocess.run(command, env=env, capture_output=True, check=False)
    if done.returncode != 0:
        return 2
    with open(REPORT, encoding="utf-8", errors="replace") as report:
        raw = json.load(report) or []
    findings, safe_raw = convert(raw)
    json.dump(
        {
            "output": {
                "engine": "gitleaks",
                "engine_version": engine_version(),
                "findings": findings,
                "truncated": len(raw) > MAX_FINDINGS,
            },
            "raw": safe_raw,
        },
        sys.stdout,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
