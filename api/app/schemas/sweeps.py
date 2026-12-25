import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from shared.db import ScanType, SweepStatus
from shared.findings import FindingStatus, ProofStatus, Severity


class SweepRequest(BaseModel):
    """Branches or tags to scan. None means the default branch."""

    versions: list[str] = Field(default_factory=list, max_length=10)
    # Which repository to scan, when the Asset has several.
    target_id: uuid.UUID | None = None


class Versions(BaseModel):
    branches: list[str]
    tags: list[str]
    listed_at: datetime | None
    is_listing: bool
    error: str | None


class SeverityCounts(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0


class SweepSummary(BaseModel):
    id: uuid.UUID
    asset_id: uuid.UUID
    asset_name: str
    target_id: uuid.UUID
    # The address as it was when the Sweep was asked for.
    target: str
    scope_id: uuid.UUID
    scope_name: str
    status: SweepStatus
    version: str | None
    commit: str | None
    message: str | None
    created_at: datetime
    finished_at: datetime | None
    finding_count: int
    severities: SeverityCounts
    requested_by: str


class ScannerState(BaseModel):
    """What one kind of scan did in a Sweep."""

    label: str
    engine: str
    engine_version: str
    status: SweepStatus


class FindingSummary(BaseModel):
    id: uuid.UUID
    asset_id: uuid.UUID
    asset_name: str
    severity: Severity
    title: str
    rule_id: str
    scanner: str
    cve: str | None
    cvss: float | None
    path: str
    line: int
    commit: str | None
    author: str | None
    committed_at: datetime | None
    cwe: str | None
    owasp: str | None
    evidence: str
    explanation: str
    guidance: str
    proof_status: ProofStatus
    proof_reason: str
    status: FindingStatus
    revision: int
    # Whether this person may change the status.
    can_change: bool


class SweepDetail(SweepSummary):
    hub_id: uuid.UUID
    can_run: bool
    scanners: list[ScannerState]
    # Whether found secrets were checked with their providers.
    checked_secrets: bool
    # Selected on the Asset, with no scanner yet. These were not scanned.
    not_scanned: list[ScanType]
    has_sbom: bool
    findings: list[FindingSummary]


class SeenIn(BaseModel):
    """A Sweep that saw a finding."""

    sweep_id: uuid.UUID
    at: datetime
    version: str | None


class FindingDetail(FindingSummary):
    hub_id: uuid.UUID
    scope_id: uuid.UUID
    scope_name: str
    # Where it was found.
    target: str
    # False when the target has since moved, so this is history.
    is_current: bool
    first_seen: SeenIn | None
    last_seen: SeenIn | None


class Vulnerability(BaseModel):
    finding_id: uuid.UUID
    severity: Severity
    advisory: str
    status: FindingStatus


class Component(BaseModel):
    name: str
    version: str
    # npm, pypi, golang and so on.
    ecosystem: str
    licenses: list[str]
    # The lock or manifest files that list it.
    files: list[str]
    vulnerabilities: list[Vulnerability]


class Inventory(BaseModel):
    """What a Sweep found the repository to be built from."""

    sweep_id: uuid.UUID
    asset_id: uuid.UUID
    asset_name: str
    hub_id: uuid.UUID
    scope_id: uuid.UUID
    scope_name: str
    version: str | None
    commit: str | None
    created_at: datetime
    # False when this Sweep produced no list. That is not the same as an empty one.
    available: bool
    truncated: bool
    components: list[Component]


class Comparison(BaseModel):
    """What changed from the base Sweep to the head Sweep."""

    base: SweepSummary
    head: SweepSummary
    new: list[FindingSummary]
    fixed: list[FindingSummary]
    unchanged: list[FindingSummary]
    # A scanner did not run fully on both, so we cannot say either way.
    not_compared: list[FindingSummary]
