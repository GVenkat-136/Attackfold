"""Clones one repository into /src and prints the commit it got."""

import json
import os
import socket
import subprocess
import sys
import time

MAX_BYTES = 500 * 1024 * 1024


def wait_for_proxy() -> None:
    for _ in range(50):
        try:
            socket.create_connection(("proxy", 8080), timeout=1).close()
            return
        except OSError:
            time.sleep(0.2)
    sys.exit(3)


def size_of(path: str) -> int:
    return sum(
        os.path.getsize(os.path.join(root, name))
        for root, _, names in os.walk(path)
        for name in names
    )


def main() -> int:
    url = sys.argv[1]
    wait_for_proxy()
    env = {**os.environ, "HOME": "/tmp", "GIT_TERMINAL_PROMPT": "0"}
    git = [
        "git",
        "-c",
        "protocol.allow=never",
        "-c",
        "protocol.https.allow=always",
        "-c",
        "http.followRedirects=false",
        "-c",
        "http.proxy=http://proxy:8080",
    ]
    clone = subprocess.run(
        [*git, "clone", "--bare", "--single-branch", "--no-tags", "--", url, "/src"],
        env=env,
        capture_output=True,
        check=False,
    )
    if clone.returncode != 0:
        return 4
    if size_of("/src") > MAX_BYTES:
        return 5
    head = subprocess.run(
        ["git", "-C", "/src", "rev-parse", "--verify", "HEAD"],
        env=env,
        capture_output=True,
        check=False,
        text=True,
    )
    print(json.dumps({"commit": head.stdout.strip() or None}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
