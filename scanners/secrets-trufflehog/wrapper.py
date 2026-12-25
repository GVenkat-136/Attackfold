"""Runs TruffleHog and prints masked findings. Only the standard library is used.

Its JSON holds the full secret, so it is read through a pipe, never written to a
file or printed, and only masked fields leave this program.

Pass "verify" to have TruffleHog ask each provider whether a secret still works.
"""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from converter import MAX_FINDINGS, convert, engine_version


def main() -> int:
    verify = sys.argv[1:] == ["verify"]
    env = {
        **os.environ,
        "HOME": "/tmp",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "safe.directory",
        "GIT_CONFIG_VALUE_0": "*",
    }
    command = [
        "trufflehog", "git", "file:///src",
        "--bare",
        "--json",
        "--no-update",
        "--log-level=-1",
        "--results=verified,unverified,unknown",
        # A comment in the repository must not be able to hide a secret.
        "--no-ignore-tag",
        *([] if verify else ["--no-verification"]),
    ]  # fmt: skip
    done = subprocess.run(command, env=env, cwd="/tmp", capture_output=True, check=False)
    if done.returncode != 0:
        return 2
    results = []
    for line in done.stdout.splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict) and "DetectorName" in item:
            results.append(item)
    findings, raw = convert(results, verify)
    json.dump(
        {
            "output": {
                "engine": "trufflehog",
                "engine_version": engine_version(),
                "findings": findings,
                "truncated": len(results) > MAX_FINDINGS,
            },
            "raw": raw,
        },
        sys.stdout,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
