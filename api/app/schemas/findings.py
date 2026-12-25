import re
import uuid
from datetime import datetime
from typing import Self

from pydantic import BaseModel, Field, field_validator, model_validator

from shared.findings import FindingStatus

# Line breaks and tabs are fine. The rest cannot be stored or has no place in a reason.
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
NEEDS_REASON = (FindingStatus.ACCEPTED_RISK, FindingStatus.DISMISSED)


class FindingRef(BaseModel):
    id: uuid.UUID
    # The revision the person was looking at.
    revision: int


class StatusChange(BaseModel):
    status: FindingStatus
    reason: str = Field(default="", max_length=500)
    findings: list[FindingRef] = Field(min_length=1, max_length=500)

    @field_validator("reason")
    @classmethod
    def tidy(cls, value: str) -> str:
        return _CONTROL.sub("", value.replace("\r\n", "\n")).strip()

    @model_validator(mode="after")
    def explain(self) -> Self:
        if self.status in NEEDS_REASON and not self.reason:
            raise ValueError("Give a reason.")
        return self


class FindingEventView(BaseModel):
    at: datetime
    by: str
    from_status: FindingStatus
    to_status: FindingStatus
    reason: str


class AssetOption(BaseModel):
    id: uuid.UUID
    name: str
