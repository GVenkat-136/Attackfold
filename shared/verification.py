"""What the API shows and what the worker checks, defined once."""

from urllib.parse import urlsplit

from shared.db import AssetKind

TASK_NAME = "workers.tasks.verification.verify_asset"
DNS_PREFIX = "_attackfold"
FILE_PATH = "/.well-known/attackfold-verification.txt"
# Kinds that are actively tested, so ownership must be proven first.
NEEDS_PROOF = frozenset({AssetKind.WEB_APP, AssetKind.API, AssetKind.AI_MODEL})


def host_of(target: str) -> str:
    return urlsplit(target).hostname or ""


def proof_value(token: str) -> str:
    return f"attackfold-verification={token}"


def dns_record_name(host: str) -> str:
    return f"{DNS_PREFIX}.{host}"


def file_url(host: str) -> str:
    # Always the standard https port, whatever port the target uses.
    return f"https://{host}{FILE_PATH}"
