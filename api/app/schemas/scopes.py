import uuid

from pydantic import BaseModel

from app.schemas.hubs import PersonSummary
from shared.db.hub import Role


class ScopeSummary(BaseModel):
    id: uuid.UUID
    name: str
    role: Role


class ScopeDetail(ScopeSummary):
    hub_id: uuid.UUID
    hub_name: str
    can_rename: bool
    can_manage_members: bool
    can_manage_assets: bool


class ScopeMemberSummary(PersonSummary):
    role: Role
    # A Hub Owner is Owner of every Scope and cannot be changed here.
    is_hub_owner: bool


class ScopeMemberRequest(BaseModel):
    role: Role
