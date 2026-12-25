"""Nothing secret may survive the conversion."""

import importlib.util
import json
from pathlib import Path

import pytest

from shared.findings import FindingData
from shared.sweeps import clone_url

SCANNER = Path(__file__).resolve().parents[2] / "scanners" / "secrets-gitleaks"
spec = importlib.util.spec_from_file_location("gitleaks_converter", SCANNER / "converter.py")
assert spec and spec.loader
converter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(converter)

SECOND = "Zq8xT2mLp0VbN4rKs7Yd"
RAW = {
    "RuleID": "generic-api-key",
    "Description": "Generic API Key",
    "File": "config.py",
    "StartLine": 3,
    "Commit": "f" * 40,
    "Author": "Dev Person",
    "Email": "dev@example.com",
    "Message": f"add key {SECOND}",
    "Match": f"api_key = REDACTED  # old {SECOND}",
    "Secret": "REDACTED",
    "Date": "2026-01-02T03:04:05Z",
}


def test_only_masked_fields_are_kept() -> None:
    findings, raw = converter.convert([RAW])
    stored = json.dumps([findings, raw])
    assert SECOND not in stored and "dev@example.com" not in stored
    assert findings[0]["evidence"] == "api_key = ••••••"
    assert set(raw[0]) == {"rule", "path", "line", "commit"}
    assert FindingData.model_validate(findings[0]).proof_status == "unconfirmed"


@pytest.mark.parametrize(
    "lead",
    [
        'curl -u admin:P@ss.w0rd! -H "Authorization: Bearer ',
        f"{SECOND}: ",
        f"{SECOND} = ",
        "P@ssword: ",
        "correct-horse-battery ",
        "x" * 70 + SECOND + " token = ",
    ],
)
def test_nothing_else_from_the_line_is_kept(lead: str) -> None:
    shown = converter.evidence(f"{lead}REDACTED")
    assert shown in ("••••••", "token = ••••••")


def test_the_name_being_assigned_is_kept() -> None:
    assert converter.evidence("GITHUB_TOKEN = REDACTED") == "GITHUB_TOKEN = ••••••"
    assert converter.evidence('  "apiKey": "REDACTED') == "apiKey = ••••••"
    assert converter.evidence("no marker here") == "••••••"


def test_a_key_in_a_file_name_is_masked_and_the_same_line_holds_two_findings() -> None:
    path = f"keys/{SECOND}/test_authentication_helpers.py"
    findings, raw = converter.convert(
        [{**RAW, "File": path, "StartColumn": column} for column in (1, 40)]
    )
    assert SECOND not in json.dumps([findings, raw])
    assert findings[0]["path"].endswith("/test_authentication_helpers.py")
    assert findings[0]["fingerprint"] != findings[1]["fingerprint"]


def test_repository_addresses_are_normalised() -> None:
    assert clone_url("https://github.com/a/b") == "https://github.com/a/b.git"
    assert clone_url("https://gitlab.com/a/b/c.git") == "https://gitlab.com/a/b/c.git"
    for bad in ("https://github.com/a/../b", "https://github.com/-a/b", "http://github.com/a/b"):
        assert clone_url(bad) is None
