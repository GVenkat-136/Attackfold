"""TruffleHog output holds the secret in many places. None of them may survive."""

import importlib.util
import json
from pathlib import Path

import pytest

from shared.findings import FindingData

SCANNER = Path(__file__).resolve().parents[2] / "scanners" / "secrets-trufflehog"
spec = importlib.util.spec_from_file_location("trufflehog_converter", SCANNER / "converter.py")
assert spec and spec.loader
converter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(converter)

# Made up, and built in pieces so secret scanners do not flag this file.
SECRET = "".join(["Zq8xT2mL", "p0VbN4rK"] * 2)
ITEM = {
    "DetectorName": "Github",
    "Verified": True,
    "Raw": SECRET,
    "RawV2": SECRET,
    "Redacted": SECRET[:8],
    "SecretParts": {"key": SECRET},
    "ExtraData": {"name": SECRET},
    "StructuredData": {"key": SECRET},
    "SourceMetadata": {
        "Data": {
            "Git": {
                "file": "app.py",
                "line": 2,
                "commit": "f" * 40,
                "email": "Dev Person <dev@example.com>",
                "timestamp": "2026-01-02 03:04:05 +0000",
                "repository": f"https://{SECRET}@example.com/r",
            }
        }
    },
}


def test_no_field_that_can_hold_the_secret_is_copied() -> None:
    findings, raw = converter.convert([ITEM], verify=True)
    stored = json.dumps([findings, raw])
    assert SECRET[:8] not in stored and "dev@example.com" not in stored
    found = FindingData.model_validate(findings[0])
    assert (found.proof_status, found.author, found.line) == ("confirmed", "Dev Person", 2)
    assert found.committed_at is not None


@pytest.mark.parametrize(
    "changes,verify,checked",
    [
        ({"Verified": False}, True, True),
        ({"Verified": False, "VerificationError": SECRET}, True, False),
        ({"Verified": True}, False, False),
    ],
)
def test_only_an_accepted_check_confirms(
    changes: dict[str, object], verify: bool, checked: bool
) -> None:
    [found], _ = converter.convert([{**ITEM, **changes}], verify)
    assert found["proof_status"] == "unconfirmed" and found["checked"] is checked
    assert SECRET not in json.dumps(found)
