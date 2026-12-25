"""Downloads the vulnerability database. This container never sees customer code.

Exit code 0 means there is a database to scan with, even if it could not be refreshed.
"""

import os
import subprocess
import sys
import time

STAMP = "/db/updated"
DATABASE = "/db/db/trivy.db"
FRESH_SECONDS = 24 * 60 * 60


def main() -> int:
    have = os.path.exists(DATABASE) and os.path.exists(STAMP)
    if have and time.time() - os.path.getmtime(STAMP) < FRESH_SECONDS:
        return 0
    # The download is too large for the small scratch folder.
    os.makedirs("/db/tmp", exist_ok=True)
    command = [
        "trivy", "image",
        "--download-db-only",
        "--cache-dir", "/db",
        "--config", "",
        "--skip-version-check",
        "--disable-telemetry",
        "--quiet",
    ]  # fmt: skip
    env = {**os.environ, "HOME": "/tmp", "TMPDIR": "/db/tmp"}
    done = subprocess.run(command, env=env, check=False, capture_output=True)
    if done.returncode != 0:
        return 0 if os.path.exists(DATABASE) else 2
    with open(STAMP, "w", encoding="utf-8"):
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
