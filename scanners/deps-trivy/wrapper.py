"""Runs Trivy and prints findings and an SBOM. Only the standard library is used.

Exit code 0 means the scan finished, with or without findings.
"""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from converter import MAX_FINDINGS, clean, convert, engine_version

CODE = "/tmp/code"
REPORT = "/tmp/report.json"
SBOM = "/tmp/sbom.json"


def run(*command: str) -> None:
    env = {
        **os.environ,
        "HOME": "/tmp",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "safe.directory",
        "GIT_CONFIG_VALUE_0": "*",
    }
    # From an empty folder, so the repository cannot supply a configuration file.
    subprocess.run(command, env=env, cwd="/tmp", capture_output=True, check=True)


# Lock files we can check ourselves. Trivy passes over a broken one without a word.
JSON_LOCKS = {"package-lock.json", "composer.lock", "Pipfile.lock"}


def broken_lock_files() -> int:
    broken = 0
    for folder, folders, names in os.walk(CODE):
        folders[:] = [name for name in folders if name not in {".git", "node_modules", "vendor"}]
        for name in JSON_LOCKS.intersection(names):
            try:
                load(os.path.join(folder, name))
            except ValueError:
                broken += 1
    return broken


def load(path: str) -> dict:
    with open(path, encoding="utf-8", errors="replace") as file:
        return json.load(file)


def main() -> int:
    quiet = ["--config", "", "--skip-version-check", "--disable-telemetry", "--quiet"]
    try:
        # A checkout, with links written as plain files so they cannot point elsewhere.
        run("git", "clone", "--quiet", "--no-hardlinks", "-c", "core.symlinks=false", "/src", CODE)
        run(
            "trivy", "fs", CODE,
            "--scanners", "vuln",
            "--cache-dir", "/db",
            "--cache-backend", "memory",
            "--skip-db-update",
            "--skip-java-db-update",
            "--offline-scan",
            "--ignorefile", "",
            "--list-all-pkgs",
            "--format", "json",
            "--output", REPORT,
            *quiet,
        )  # fmt: skip
        # "convert" takes fewer flags than "fs".
        run("trivy", "convert", "--format", "cyclonedx", "--output", SBOM, "--quiet", REPORT)
    except subprocess.CalledProcessError:
        return 2
    findings, raw, total = convert(load(REPORT))
    json.dump(
        {
            "output": {
                "engine": "trivy",
                "engine_version": engine_version(),
                "findings": findings,
                "truncated": total > MAX_FINDINGS,
                "skipped": broken_lock_files(),
                "sbom": clean(load(SBOM)),
            },
            "raw": raw,
        },
        sys.stdout,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
