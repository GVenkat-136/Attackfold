"""What the API shows and what the worker checks, defined once."""

from urllib.parse import urlsplit

from shared.db import TargetType

TASK_NAME = "workers.tasks.verification.verify_asset"
DNS_PREFIX = "_attackfold"
FILE_PATH = "/.well-known/attackfold-verification.txt"
# Targets that are actively tested, so ownership must be proven first.
NEEDS_PROOF = frozenset({TargetType.WEB, TargetType.API, TargetType.AI_ENDPOINT})


def host_of(target: str) -> str:
    return urlsplit(target).hostname or ""


def proof_value(token: str) -> str:
    return f"attackfold-verification={token}"


def dns_record_name(host: str) -> str:
    return f"{DNS_PREFIX}.{host}"


def file_url(host: str) -> str:
    # Always the standard https port, whatever port the target uses.
    return f"https://{host}{FILE_PATH}"
