import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from shared.db import SweepStatus
from shared.findings import ProofStatus, Severity


class SweepRequest(BaseModel):
    """Branches or tags to scan. None means the default branch."""

    versions: list[str] = Field(default_factory=list, max_length=10)


class Versions(BaseModel):
    branches: list[str]
    tags: list[str]
    listed_at: datetime | None
    is_listing: bool
    error: str | None


class SweepSummary(BaseModel):
    id: uuid.UUID
    asset_id: uuid.UUID
    asset_name: str
    scope_id: uuid.UUID
    scope_name: str
    status: SweepStatus
    version: str | None
    commit: str | None
    message: str | None
    created_at: datetime
    finished_at: datetime | None
    finding_count: int


class FindingSummary(BaseModel):
    id: uuid.UUID
    asset_id: uuid.UUID
    asset_name: str
    severity: Severity
    title: str
    rule_id: str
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


class SweepDetail(SweepSummary):
    hub_id: uuid.UUID
    can_run: bool
    findings: list[FindingSummary]


class Comparison(BaseModel):
    """What changed from the base Sweep to the head Sweep."""

    base: SweepSummary
    head: SweepSummary
    new: list[FindingSummary]
    fixed: list[FindingSummary]
    unchanged: list[FindingSummary]
    # A scanner did not run fully on both, so we cannot say either way.
    not_compared: list[FindingSummary]
