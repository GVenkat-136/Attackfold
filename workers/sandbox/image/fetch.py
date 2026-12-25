"""Clones one repository into /src and prints the commit it got."""

import base64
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


MAX_NAMES = 500


def list_versions(git: list[str], env: dict[str, str], url: str) -> int:
    done = subprocess.run(
        [*git, "ls-remote", "--heads", "--tags", "--refs", "--", url],
        env=env,
        capture_output=True,
        check=False,
    )
    if done.returncode != 0:
        return 4
    names: dict[str, list[str]] = {"heads": [], "tags": []}
    for line in done.stdout.decode("utf-8", "replace").splitlines():
        _, _, ref = line.partition("\t")
        parts = ref.split("/", 2)
        if len(parts) == 3 and parts[1] in names and len(names[parts[1]]) < MAX_NAMES:
            names[parts[1]].append(parts[2])
    print(json.dumps({"branches": names["heads"], "tags": names["tags"]}))
    return 0


def main() -> int:
    mode, url, version = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""
    # A token for a private repository arrives on standard input, or an empty line.
    token = sys.stdin.readline().strip()
    wait_for_proxy()
    env = {**os.environ, "HOME": "/tmp", "GIT_TERMINAL_PROMPT": "0"}
    if token:
        # Held in this process's environment only: not the address, so not the saved config.
        basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        env["GIT_CONFIG_COUNT"] = "1"
        env["GIT_CONFIG_KEY_0"] = "http.https://github.com/.extraHeader"
        env["GIT_CONFIG_VALUE_0"] = f"Authorization: Basic {basic}"
    git = [
        "git",
        "-c", "protocol.allow=never",
        "-c", "protocol.https.allow=always",
        "-c", "http.followRedirects=false",
        "-c", "http.proxy=http://proxy:8080",
    ]  # fmt: skip
    if mode == "versions":
        return list_versions(git, env, url)
    wanted = ["--branch", version] if version else []
    clone = subprocess.run(
        [*git, "clone", "--bare", "--single-branch", "--no-tags", *wanted, "--", url, "/src"],
        env=env,
        capture_output=True,
        check=False,
    )
    if clone.returncode != 0:
        return 4
    if size_of("/src") > MAX_BYTES:
        return 5
    head = subprocess.run(
        ["git", "-C", "/src", "rev-parse", "--verify", "HEAD^{commit}"],
        env=env,
        capture_output=True,
        check=False,
        text=True,
    )
    print(json.dumps({"commit": head.stdout.strip() or None}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
