"""Runs Opengrep and prints masked findings. Only the standard library is used.

Exit code 0 means the scan finished, with or without findings.
"""

import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from converter import MAX_FINDINGS, convert, engine_version

CODE = "/tmp/code"
# Opengrep passes over anything larger.
MAX_BYTES = 1_000_000
SOURCE = (".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".cs", ".c", ".yaml", ".yml")
IGNORED = {".git", "node_modules", "vendor"}


def skipped_files(report: dict) -> int:
    """Files too large to read, or that ran out of time or memory."""
    skipped = {str(error.get("path")) for error in report.get("errors") or [] if error.get("path")}
    for folder, folders, names in os.walk(CODE):
        folders[:] = [name for name in folders if name not in IGNORED]
        for name in names:
            path = os.path.join(folder, name)
            large = os.path.getsize(path) > MAX_BYTES
            if large and name.endswith(SOURCE) and not name.endswith(".min.js"):
                skipped.add(os.path.relpath(path, CODE))
    return len(skipped)


def main() -> int:
    env = {
        **os.environ,
        "HOME": "/tmp",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "safe.directory",
        "GIT_CONFIG_VALUE_0": "*",
    }
    clone = subprocess.run(
        ["git", "clone", "--quiet", "--no-hardlinks", "-c", "core.symlinks=false", "/src", CODE],
        env=env, cwd="/tmp", capture_output=True, check=False,
    )  # fmt: skip
    if clone.returncode != 0:
        return 2
    # Replaces the repository's own ignore files, so it cannot hide code from us.
    for folder, _, names in os.walk(CODE):
        if ".semgrepignore" in names:
            os.remove(os.path.join(folder, ".semgrepignore"))
    shutil.copyfile("/app/semgrepignore", os.path.join(CODE, ".semgrepignore"))
    command = [
        "opengrep", "scan",
        "--config", "/app/rules/elttam",
        "--config", "/app/rules/attackfold",
        "--json",
        "--disable-nosem",
        "--no-git-ignore",
        "--jobs", "1",
        "--timeout", "10",
        "--max-memory", "700",
        ".",
    ]  # fmt: skip
    done = subprocess.run(command, env=env, cwd=CODE, capture_output=True, check=False)
    try:
        report = json.loads(done.stdout)
    except ValueError:
        return 2
    if done.returncode not in (0, 1):
        return 2
    findings, raw, total = convert(report, CODE)
    json.dump(
        {
            "output": {
                "engine": "opengrep",
                "engine_version": engine_version(),
                "findings": findings,
                "truncated": total > MAX_FINDINGS,
                "skipped": skipped_files(report),
            },
            "raw": raw,
        },
        sys.stdout,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
