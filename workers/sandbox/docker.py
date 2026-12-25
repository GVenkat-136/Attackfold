"""Runs a Sweep's containers. Each is new, limited, and removed afterwards."""

import contextlib
import json
import subprocess
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
FETCH_IMAGE = "attackfold/fetch:1"
FETCH_SECONDS = 300
SCAN_SECONDS = 300
MAX_OUTPUT = 20 * 1024 * 1024
# Put on everything we create, so what a dead worker left behind can be found.
LABEL = "attackfold.created"
LEFT_OVER_SECONDS = 60 * 60

FETCH_PROBLEMS = {
    4: "We could not fetch the repository. Check the address. A private repository must be "
    "connected on the Integrations page.",
    5: "This repository is too large to scan yet.",
}


class SandboxError(Exception):
    """Carries a sentence that is safe to show. Container output is never included."""


class TookTooLong(SandboxError):
    """Trying again would only take as long again."""


@dataclass
class Source:
    volume: str
    commit: str | None


# No privileges, a read-only file system and hard limits, for every container.
LIMITS = [
    "--user", "10001:10001",
    "--read-only",
    "--tmpfs", "/tmp:rw,noexec,nosuid,size=256m",
    "--cap-drop", "ALL",
    "--security-opt", "no-new-privileges",
    "--memory", "1g",
    "--memory-swap", "1g",
    "--cpus", "1",
    "--pids-limit", "128",
    "--log-driver", "none",
]  # fmt: skip


def docker(*args: str, timeout: int = 60) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["docker", *args], capture_output=True, timeout=timeout, check=False)


def _must(*args: str) -> None:
    if docker(*args).returncode != 0:
        raise SandboxError("We could not start the scan sandbox.")


def _label() -> list[str]:
    return ["--label", f"{LABEL}={int(time.time())}"]


def remove(*args: str) -> None:
    """Cleans one thing up. A slow or failed removal must not stop the next."""
    try:
        docker(*args)
    except subprocess.TimeoutExpired:
        pass


def remove_left_overs() -> None:
    """Removes containers, networks and code copies that outlived their Sweep."""
    kinds = [
        (("ps", "--all"), ".Names", ("rm", "--force")),
        (("network", "ls"), ".Name", ("network", "rm")),
        (("volume", "ls"), ".Name", ("volume", "rm", "--force")),
    ]
    for listing, name, removal in kinds:
        columns = f'{{{{{name}}}}} {{{{.Label "{LABEL}"}}}}'
        done = docker(*listing, "--filter", f"label={LABEL}", "--format", columns)
        for line in done.stdout.decode().splitlines():
            found, _, created = line.partition(" ")
            if created.isdigit() and time.time() - int(created) > LEFT_OVER_SECONDS:
                remove(*removal, found)


def _run(name: str, timeout: int, *args: str, stdin: bytes | None = None) -> tuple[int, bytes]:
    """Runs a container to its end, reading no more output than we accept."""
    # Input goes through a pipe, so it never shows in a command line or container settings.
    interactive = [] if stdin is None else ["--interactive"]
    command = ["docker", "run", "--name", name, *interactive, *_label(), *LIMITS, *args]
    process = subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL if stdin is None else subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    timer = threading.Timer(timeout, process.kill)
    timer.start()
    try:
        assert process.stdout is not None
        if stdin is not None and process.stdin is not None:
            with contextlib.suppress(BrokenPipeError):
                process.stdin.write(stdin)
                process.stdin.close()
        output = process.stdout.read(MAX_OUTPUT + 1)
        if len(output) > MAX_OUTPUT:
            process.kill()
            raise SandboxError("The scanner failed.")
        code = process.wait()
        if not timer.is_alive():
            raise TookTooLong("The scan took too long and was stopped.")
        return code, output
    finally:
        timer.cancel()
        process.kill()
        process.wait()
        remove("rm", "--force", name)


@contextmanager
def _only_route_to(run_id: str, hosts: list[str]) -> Iterator[str]:
    """A network whose only way out is a proxy that reaches the listed hosts."""
    network, proxy = f"af-net-{run_id}", f"af-proxy-{run_id}"
    try:
        # "internal" means no route out, and "isolated" no address on this machine either.
        _must(
            "network", "create", *_label(), "--internal",
            "--opt", "com.docker.network.bridge.gateway_mode_ipv4=isolated", network,
        )  # fmt: skip
        _must(
            "run", "--detach", "--name", proxy, *_label(), *LIMITS,
            "--env", f"ALLOWED_HOSTS={','.join(hosts)}",
            FETCH_IMAGE, "timeout", str(FETCH_SECONDS + 60), "python", "-I", "/app/proxy.py",
        )  # fmt: skip
        _must("network", "connect", "--alias", "proxy", network, proxy)
        yield network
    finally:
        remove("rm", "--force", proxy)
        remove("network", "rm", network)


def _fetch(
    run_id: str, network: str, mounts: list[str], token: str | None, *arguments: str
) -> bytes:
    code, output = _run(
        f"af-fetch-{run_id}", FETCH_SECONDS,
        "--network", network, "--ulimit", "fsize=524288000", *mounts,
        FETCH_IMAGE, "timeout", str(FETCH_SECONDS), "python", "-I", "/app/fetch.py", *arguments,
        stdin=(token or "").encode() + b"\n",
    )  # fmt: skip
    if code != 0:
        raise SandboxError(FETCH_PROBLEMS.get(code, FETCH_PROBLEMS[4]))
    return output


@contextmanager
def fetched_repository(
    run_id: str, url: str, version: str | None = None, token: str | None = None
) -> Iterator[Source]:
    """Clones one branch or tag into a new volume, which is removed afterwards."""
    volume = f"af-src-{run_id}"
    try:
        _must("volume", "create", *_label(), volume)
        mounts = ["--mount", f"type=volume,source={volume},target=/src"]
        with _only_route_to(run_id, [urlsplit(url).netloc]) as network:
            output = _fetch(run_id, network, mounts, token, "clone", url, version or "")
        yield Source(volume, json.loads(output)["commit"])
    finally:
        remove("volume", "rm", "--force", volume)


def repository_versions(run_id: str, url: str, token: str | None = None) -> bytes:
    """The branch and tag names, as JSON. Nothing is downloaded."""
    with _only_route_to(run_id, [urlsplit(url).netloc]) as network:
        return _fetch(run_id, network, [], token, "versions", url)


def update_database(scanner: str, image: str) -> None:
    """Refreshes a scanner's database in a container that never sees customer code."""
    name = f"af-db-{scanner}"
    command = [
        "docker", "run", "--rm", "--name", name, *_label(), *LIMITS,
        "--mount", f"type=volume,source=attackfold-db-{scanner},target=/db",
        "--entrypoint", "timeout", image, "600", "python", "-I", "/app/update.py",
    ]  # fmt: skip
    # The name is a lock: only one update of a database runs at a time.
    for _ in range(60):
        try:
            done = subprocess.run(command, capture_output=True, timeout=660, check=False)
        except subprocess.TimeoutExpired as error:
            remove("rm", "--force", name)
            raise SandboxError("We could not download the vulnerability database.") from error
        if done.returncode == 0:
            return
        if b"is already in use" not in done.stderr:
            break
        time.sleep(10)
    raise SandboxError("We could not download the vulnerability database.")


def run_scanner(
    run_id: str,
    image: str,
    source: Source,
    database: str | None = None,
    verify_hosts: list[str] | None = None,
) -> bytes:
    """Runs one scanner with the code mounted read only.

    It has no network, unless it may ask named providers whether a secret works.
    """
    mounts = ["--mount", f"type=volume,source={source.volume},target=/src,readonly"]
    if database:
        mounts += ["--mount", f"type=volume,source=attackfold-db-{database},target=/db,readonly"]
    with _scanner_network(run_id, verify_hosts) as (network, arguments):
        code, output = _run(f"af-scan-{run_id}", SCAN_SECONDS, *network, *mounts, image, *arguments)
    if code != 0:
        raise SandboxError("The scanner failed.")
    return output


@contextmanager
def _scanner_network(run_id: str, hosts: list[str] | None) -> Iterator[tuple[list[str], list[str]]]:
    """The network options for a scanner, and what to tell it."""
    if not hosts:
        yield ["--network", "none"], []
        return
    with _only_route_to(run_id, hosts) as network:
        proxy = "http://proxy:8080"
        yield ["--network", network, "--env", f"HTTPS_PROXY={proxy}"], ["verify"]
