"""What each Asset category can be assessed for, and which of it works today.

An assessment is available only when an installed scanner supports it for the
category's kind of target, so adding a scanner is what turns it on.
"""

from dataclasses import dataclass
from enum import StrEnum

from shared.db import (
    CATEGORY_OF_KIND,
    TYPE_OF_KIND,
    AssetKind,
    Category,
    ScanType,
    TargetType,
)
from shared.scanners import scanners_for


class Approach(StrEnum):
    SOURCE = "source"
    LIVE = "live"


@dataclass(frozen=True)
class Assessment:
    name: str
    approach: Approach
    # None while there is no scan type to ask for.
    scan_type: ScanType | None = None


S, L = Approach.SOURCE, Approach.LIVE
_CODE = (
    Assessment("Code Scanning (SAST)", S, ScanType.CODE),
    Assessment("Secret Scanning", S, ScanType.SECRETS),
    Assessment("Dependency Scanning (SCA)", S, ScanType.DEPENDENCIES),
    Assessment("SBOM Generation", S, ScanType.CONTAINERS_SBOM),
)
CATALOGUE: dict[Category, tuple[Assessment, ...]] = {
    Category.WEB_APPLICATION: (
        *_CODE,
        Assessment("Dynamic Testing (DAST)", L, ScanType.DYNAMIC),
        Assessment("Asset Discovery", L),
    ),
    Category.API: (
        *_CODE,
        Assessment("API Definition Analysis", S),
        Assessment("API Security Testing", L, ScanType.DYNAMIC),
        Assessment("API Discovery", L),
    ),
    Category.MOBILE_APPLICATION: (
        *_CODE,
        Assessment("App Binary Analysis", L, ScanType.MOBILE_ANALYSIS),
        Assessment("Runtime Testing", L),
    ),
    Category.INFRASTRUCTURE: (
        *_CODE,
        Assessment("Infrastructure as Code Scanning", S),
        Assessment("Cloud Security Posture (CSPM)", L, ScanType.INFRASTRUCTURE),
        Assessment("Network Exposure", L),
    ),
    Category.AI_APPLICATION: (
        *_CODE,
        Assessment("AI Red Teaming", L, ScanType.RED_TEAMING),
        Assessment("Agent Security Testing", L),
    ),
    Category.CODE_PROJECT: _CODE,
}
# The targets each category can hold. Every one can have source code.
TARGET_TYPES: dict[Category, tuple[TargetType, ...]] = {
    Category.WEB_APPLICATION: (TargetType.REPOSITORY, TargetType.WEB),
    Category.API: (TargetType.REPOSITORY, TargetType.API),
    Category.MOBILE_APPLICATION: (TargetType.REPOSITORY, TargetType.MOBILE_BUILD),
    Category.INFRASTRUCTURE: (TargetType.REPOSITORY, TargetType.CLOUD_ACCOUNT),
    Category.AI_APPLICATION: (TargetType.REPOSITORY, TargetType.AI_ENDPOINT),
    Category.CODE_PROJECT: (TargetType.REPOSITORY,),
}
# The older `kind` field of an Asset that has no target yet.
KIND_OF_CATEGORY: dict[Category, AssetKind] = {
    category: kind for kind, category in CATEGORY_OF_KIND.items()
}
KIND_OF_TYPE: dict[TargetType, AssetKind] = {
    kind_type: kind for kind, kind_type in TYPE_OF_KIND.items()
}


def is_available(category: Category, assessment: Assessment) -> bool:
    if assessment.scan_type is None:
        return False
    return any(
        scanners_for(target_type.value, [assessment.scan_type.value])
        for target_type in TARGET_TYPES[category]
        if (target_type is TargetType.REPOSITORY) == (assessment.approach is Approach.SOURCE)
    )
