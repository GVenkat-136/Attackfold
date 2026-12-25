from pydantic import BaseModel

from shared.capabilities import Approach
from shared.db import AssetKind, Category, ScanType, TargetType


class AssessmentInfo(BaseModel):
    name: str
    approach: Approach
    scan_type: ScanType | None
    # False means it is planned. Nothing is scanned for it.
    available: bool


class CategoryInfo(BaseModel):
    category: Category
    # The Asset kind that holds this category's targets today.
    kind: AssetKind
    target_types: list[TargetType]
    assessments: list[AssessmentInfo]
