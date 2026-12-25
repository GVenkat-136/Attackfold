import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import Name
from shared.db import (
    AssetKind,
    Environment,
    Exposure,
    ScanType,
    VerificationMethod,
    VerificationStatus,
)


class AssetUpdate(BaseModel):
    name: Name
    target: str = Field(min_length=1, max_length=2048)
    platform: str | None = None
    scan_types: list[ScanType] = Field(max_length=8)
    # Ask each provider whether a found secret still works. This signs in with it.
    verify_secrets: bool = False
    # Ignored for repositories.
    environment: Environment | None = None
    exposure: Exposure | None = None


class AssetCreate(AssetUpdate):
    kind: AssetKind


class AssetSummary(BaseModel):
    id: uuid.UUID
    name: str
    kind: AssetKind
    target: str
    # Null for kinds that need no ownership proof.
    verification_status: VerificationStatus | None
    environment: Environment | None
    exposure: Exposure | None


class Proof(BaseModel):
    status: VerificationStatus
    message: str | None
    verified_at: datetime | None
    dns_record_name: str
    file_url: str
    value: str


class AssetDetail(AssetSummary):
    platform: str | None
    scan_types: list[ScanType]
    verify_secrets: bool
    scope_id: uuid.UUID
    scope_name: str
    hub_id: uuid.UUID
    can_manage: bool
    proof: Proof | None


class VerificationRequest(BaseModel):
    method: VerificationMethod
