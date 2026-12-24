import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.hub import Role


class UserSummary(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    avatar_url: str | None


class HubSummary(BaseModel):
    id: uuid.UUID
    name: str
    role: Role
    plan: str
    trial_ends_at: datetime | None


class MeResponse(BaseModel):
    user: UserSummary
    hubs: list[HubSummary]
