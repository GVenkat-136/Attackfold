import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.hub import Role


class HubSummary(BaseModel):
    id: uuid.UUID
    name: str
    role: Role
    plan: str
    trial_ends_at: datetime | None


class HubDetail(HubSummary):
    can_create_scope: bool
    can_rename: bool


class PersonSummary(BaseModel):
    user_id: uuid.UUID
    name: str
    email: str
    avatar_url: str | None
