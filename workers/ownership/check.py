import secrets

import dns.exception
import dns.resolver

from shared.db import VerificationMethod
from shared.verification import FILE_PATH, dns_record_name, proof_value
from workers.ownership.public_http import FetchError, fetch_text

# The messages stay general, so a check reveals nothing about any network.
DNS_NOT_FOUND = "We did not find the DNS record. New records can take a while to appear."
FILE_NOT_FOUND = "We could not read the file from a public address for this host."
MISMATCH = "We found it, but the value does not match."


def txt_records(name: str) -> list[str]:
    try:
        answer = dns.resolver.resolve(name, "TXT", lifetime=5.0)
    except dns.exception.DNSException:
        return []
    return [b"".join(record.strings).decode("utf-8", errors="replace") for record in answer]


def _matches(found: str, expected: str) -> bool:
    return secrets.compare_digest(found.strip().encode(), expected.encode())


def check_ownership(method: VerificationMethod, host: str, token: str) -> str | None:
    """Returns None when proven, or a sentence saying why not."""
    expected = proof_value(token)
    if method is VerificationMethod.DNS:
        records = txt_records(dns_record_name(host))
        if not records:
            return DNS_NOT_FOUND
        return None if any(_matches(record, expected) for record in records) else MISMATCH
    try:
        body = fetch_text(host, FILE_PATH)
    except FetchError:
        return FILE_NOT_FOUND
    return None if _matches(body, expected) else MISMATCH
