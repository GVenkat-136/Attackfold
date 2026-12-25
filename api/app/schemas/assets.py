import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import Name
from shared.db import (
    AssetKind,
    Category,
    Environment,
    Exposure,
    ScanType,
    TargetType,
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
    environment: Environment | None = None
    # Ignored for repositories.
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
    category: Category
    target_count: int


class Proof(BaseModel):
    status: VerificationStatus
    message: str | None
    verified_at: datetime | None
    dns_record_name: str
    file_url: str
    value: str


class TargetFields(BaseModel):
    address: str = Field(min_length=1, max_length=2048)
    platform: str | None = None
    # Repositories only. Empty means the default branch.
    branch: str | None = Field(None, max_length=200)
    environment: Environment | None = None
    # Ignored for repositories.
    exposure: Exposure | None = None
    scan_types: list[ScanType] = Field(max_length=8)
    verify_secrets: bool = False
    # The part of the Asset it belongs to, by name. Empty means none.
    component: str = Field("", max_length=100)


class TargetRequest(TargetFields):
    type: TargetType


class TargetDetail(BaseModel):
    id: uuid.UUID
    type: TargetType
    address: str
    platform: str | None
    branch: str | None
    environment: Environment | None
    exposure: Exposure | None
    scan_types: list[ScanType]
    verify_secrets: bool
    component: str
    # Null for targets that need no ownership proof.
    proof: Proof | None


class NewAsset(BaseModel):
    """An Asset by category. It may start with no target at all."""

    category: Category
    name: Name
    description: str = Field("", max_length=1000)
    targets: list[TargetRequest] = Field(default_factory=list, max_length=10)


class AssetProfile(BaseModel):
    name: Name
    description: str = Field("", max_length=1000)
    category: Category


class AssetDetail(AssetSummary):
    description: str
    targets: list[TargetDetail]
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
