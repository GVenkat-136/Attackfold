import uuid

from pydantic import BaseModel

from app.schemas.hubs import HubSummary


class UserSummary(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    avatar_url: str | None


class MeResponse(BaseModel):
    user: UserSummary
    hubs: list[HubSummary]
