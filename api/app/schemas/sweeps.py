import uuid
from datetime import datetime

from pydantic import BaseModel

from shared.db import SweepStatus
from shared.findings import ProofStatus, Severity


class SweepSummary(BaseModel):
    id: uuid.UUID
    asset_id: uuid.UUID
    asset_name: str
    scope_id: uuid.UUID
    scope_name: str
    status: SweepStatus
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
