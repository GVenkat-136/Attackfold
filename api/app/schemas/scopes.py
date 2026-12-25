import re
import uuid
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.schemas.common import Name
from app.schemas.hubs import PersonSummary
from shared.db import Compliance, Criticality, DataType, Lifecycle
from shared.db.hub import Role

_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def _tidy_text(value: str) -> str:
    # Line breaks and tabs are fine. The rest cannot be stored.
    return _CONTROL.sub("", value.replace("\r\n", "\n")).strip()


Tag = Annotated[str, StringConstraints(max_length=30)]


class ScopeRequest(BaseModel):
    """Only the name is required. A change leaves out what it does not touch."""

    name: Name
    description: str = Field(default="", max_length=1000)
    criticality: Criticality | None = None
    lifecycle: Lifecycle | None = None
    data_types: list[DataType] = Field(default_factory=list, max_length=5)
    compliance: list[Compliance] = Field(default_factory=list, max_length=6)
    tags: list[Tag] = Field(default_factory=list, max_length=10)
    contact_id: uuid.UUID | None = None

    @field_validator("description")
    @classmethod
    def tidy_description(cls, value: str) -> str:
        return _tidy_text(value)

    @field_validator("data_types", "compliance")
    @classmethod
    def no_repeats(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(value))

    @field_validator("data_types")
    @classmethod
    def none_stands_alone(cls, value: list[DataType]) -> list[DataType]:
        if DataType.NONE in value and len(value) > 1:
            raise ValueError("Choose None or the kinds of data, not both.")
        return value

    @field_validator("tags")
    @classmethod
    def tidy_tags(cls, value: list[str]) -> list[str]:
        cleaned = (_tidy_text(tag).replace("\n", " ") for tag in value)
        return list({tag.lower(): tag for tag in cleaned if tag}.values())


class ScopeSummary(BaseModel):
    id: uuid.UUID
    name: str
    role: Role
    criticality: Criticality | None


class ScopeDetail(ScopeSummary):
    hub_id: uuid.UUID
    hub_name: str
    can_rename: bool
    can_manage_members: bool
    can_manage_assets: bool
    can_delete: bool
    description: str
    lifecycle: Lifecycle | None
    data_types: list[DataType]
    compliance: list[Compliance]
    tags: list[str]
    contact_id: uuid.UUID | None
    contact_name: str | None


class ContactOption(BaseModel):
    """Someone in the Scope who can be its security contact."""

    id: uuid.UUID
    name: str


class ScopeMemberSummary(PersonSummary):
    role: Role
    # A Hub Owner is Owner of every Scope and cannot be changed here.
    is_hub_owner: bool


class ScopeMemberRequest(BaseModel):
    role: Role
