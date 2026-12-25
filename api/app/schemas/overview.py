import uuid
from datetime import datetime

from pydantic import BaseModel

from shared.db import AssetKind, Category, Environment, Exposure, SweepStatus


class OpenCounts(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0


class HubAsset(BaseModel):
    id: uuid.UUID
    name: str
    kind: AssetKind
    category: Category
    environment: Environment | None
    exposure: Exposure | None
    scope_id: uuid.UUID
    scope_name: str
    # Empty when it has never been scanned, which is not the same as clean.
    last_sweep_id: uuid.UUID | None
    last_sweep_status: SweepStatus | None
    last_sweep_at: datetime | None
    open_findings: OpenCounts


class ActivityEntry(BaseModel):
    at: datetime
    actor: str
    message: str
    # Where to go to see it, when it still exists.
    link: str | None
