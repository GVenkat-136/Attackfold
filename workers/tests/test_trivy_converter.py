"""Trivy results in the common format, with no credentials kept."""

import importlib.util
import json
from collections.abc import Mapping
from pathlib import Path

from shared.findings import FindingData

SCANNER = Path(__file__).resolve().parents[2] / "scanners" / "deps-trivy"
spec = importlib.util.spec_from_file_location("trivy_converter", SCANNER / "converter.py")
assert spec and spec.loader
converter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(converter)

ITEM = {
    "VulnerabilityID": "CVE-2021-23337",
    "PkgName": "lodash",
    "InstalledVersion": "4.17.20",
    "FixedVersion": "4.17.21",
    "Severity": "HIGH",
    "SeveritySource": "ghsa",
    "CweIDs": ["CWE-77"],
    "Title": "Command injection",
    "CVSS": {"ghsa": {"V3Score": 7.2}, "nvd": {"V3Score": 9.8}},
}


def report(*items: Mapping[str, object]) -> dict[str, object]:
    return {"Results": [{"Target": "package-lock.json", "Vulnerabilities": list(items)}]}


def test_a_vulnerability_becomes_a_finding() -> None:
    findings, raw, total = converter.convert(report(ITEM))
    found = FindingData.model_validate(findings[0])
    assert (found.severity, found.cvss, found.cve, total) == ("high", 7.2, "CVE-2021-23337", 1)
    assert (
        found.guidance == "Update lodash. Fixed in version 4.17.21."
        and raw[0]["rule"] == "CVE-2021-23337"
    )


def test_unknown_severity_and_no_fix_are_said_plainly() -> None:
    item = {"VulnerabilityID": "GHSA-x", "PkgName": "a", "Severity": "UNKNOWN"}
    found = FindingData.model_validate(converter.convert(report(item))[0][0])
    assert (found.severity, found.cve, found.cvss) == ("info", None, None)
    assert "No fixed version" in found.guidance


def test_credentials_in_addresses_are_removed() -> None:
    address = "https://bob:hunter2@example.com/p.tgz"
    cleaned = json.dumps(converter.clean({"components": [{"purl": address, address: [address]}]}))
    assert "hunter2" not in cleaned and "https://example.com/p.tgz" in cleaned


def test_encoded_and_token_shaped_credentials_are_removed() -> None:
    purl = "pkg:npm/p@git%2Bhttps:%2F%2Ftok3n%40github.com%2Fo%2Fp.git%23abc"
    query = "https://example.com/p.tgz?access_token=abc123&v=1"
    cleaned = json.dumps(converter.clean([purl, query, "ghp_" + "a1" * 18]))
    assert "tok3n" not in cleaned and "abc123" not in cleaned and "ghp_" not in cleaned


def test_an_address_is_cleaned_before_it_is_cut_short() -> None:
    item = {**ITEM, "InstalledVersion": "https://" + "s3cret" * 30 + "@example.com/p"}
    assert "s3cret" not in json.dumps(converter.convert(report(item))[0])
