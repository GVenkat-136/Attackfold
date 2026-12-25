"""The components of a Sweep, read from its stored CycloneDX document."""

import re
import uuid
from collections import defaultdict
from typing import Any
from urllib.parse import unquote

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.schemas.sweeps import Component, Vulnerability
from shared.db import Finding, ScannerRun, SweepFinding
from shared.findings import FindingStatus, Severity

# The document comes from scanning an untrusted repository, so everything is bounded.
MAX_COMPONENTS = 5000
# Lock files followed through the dependency graph. Each one is a walk over it.
MAX_FILES = 100
SEVERITY_ORDER = [severity.value for severity in Severity]
ECOSYSTEM = re.compile(r"pkg:([a-z0-9.+-]+)/")


def document_for(db: Session, sweep_id: uuid.UUID) -> dict[str, Any] | None:
    query = select(ScannerRun.sbom).where(
        ScannerRun.sweep_id == sweep_id, ScannerRun.sbom.is_not(None)
    )
    document: dict[str, Any] | None = db.scalar(query.limit(1))
    return document


def _text(value: object, limit: int = 200) -> str:
    return value[:limit] if isinstance(value, str) else ""


def _items(value: object) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _files(document: dict[str, Any]) -> dict[str, set[str]]:
    """Which files lead to each component, directly or through another package."""
    needs = {
        _text(entry.get("ref"), 500): [ref for ref in entry.get("dependsOn") or [] if ref]
        for entry in _items(document.get("dependencies"))
    }
    files: dict[str, set[str]] = defaultdict(set)
    apps = [c for c in _items(document.get("components")) if c.get("type") == "application"]
    for app in apps[:MAX_FILES]:
        name, seen = _text(app.get("name"), 1000), set[str]()
        waiting = [_text(app.get("bom-ref"), 500)]
        while waiting:
            for ref in needs.get(waiting.pop(), []):
                if isinstance(ref, str) and ref not in seen:
                    seen.add(ref)
                    waiting.append(ref)
        for ref in seen:
            files[ref].add(name)
    return files


def _licenses(item: dict[str, Any]) -> list[str]:
    found = []
    for entry in _items(item.get("licenses")):
        license_ = entry.get("license")
        named = license_ if isinstance(license_, dict) else {}
        found.append(_text(named.get("id") or named.get("name") or entry.get("expression")))
    return sorted({name for name in found if name})[:10]


def _vulnerabilities(db: Session, sweep_id: uuid.UUID) -> dict[tuple[str, str], list[Finding]]:
    """This Sweep's dependency findings, by package and version."""
    query = (
        select(Finding)
        .join(SweepFinding, SweepFinding.finding_id == Finding.id)
        .where(SweepFinding.sweep_id == sweep_id, Finding.scanner.startswith("deps-"))
    )
    found: dict[tuple[str, str], list[Finding]] = defaultdict(list)
    for finding in db.scalars(query):
        # The title starts "package version: summary".
        package, _, version = finding.title.split(": ", 1)[0].rpartition(" ")
        found[package, version].append(finding)
    return found


def components(
    db: Session, sweep_id: uuid.UUID, document: dict[str, Any]
) -> tuple[list[Component], bool]:
    """The packages, the vulnerable ones first, and whether any were left out."""
    listed = [c for c in _items(document.get("components")) if c.get("type") == "library"]
    files = _files(document)
    found = _vulnerabilities(db, sweep_id)
    result = []
    for item in listed[:MAX_COMPONENTS]:
        purl = _text(item.get("purl"), 500)
        match = ECOSYSTEM.match(purl)
        ecosystem = match.group(1) if match else ""
        group, name = _text(item.get("group")), _text(item.get("name"))
        if group:
            name = f"{group}{':' if ecosystem == 'maven' else '/'}{name}"
        version = _text(item.get("version"), 100)
        here = sorted(files.get(_text(item.get("bom-ref"), 500), set()))
        matching = [
            finding
            for finding in found.get((name or unquote(purl), version), [])
            # The same package in another file is a finding of that file.
            if not here or finding.path in here
        ]
        matching.sort(key=lambda f: (SEVERITY_ORDER.index(f.severity), f.rule_id))
        result.append(
            Component(
                name=name,
                version=version,
                ecosystem=ecosystem,
                licenses=_licenses(item),
                files=here[:20],
                vulnerabilities=[
                    Vulnerability(
                        finding_id=f.id,
                        severity=Severity(f.severity),
                        advisory=f.cve or f.rule_id,
                        status=FindingStatus(f.status),
                    )
                    for f in matching
                ],
            )
        )

    def worst(component: Component) -> tuple[int, str]:
        open_ones = [v for v in component.vulnerabilities if v.status is FindingStatus.OPEN]
        rank = (
            SEVERITY_ORDER.index(open_ones[0].severity.value) if open_ones else len(SEVERITY_ORDER)
        )
        return rank, component.name.lower()

    result.sort(key=worst)
    return result, len(listed) > MAX_COMPONENTS
