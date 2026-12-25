from fastapi import APIRouter

from app.auth.dependencies import CurrentUser
from app.schemas.categories import AssessmentInfo, CategoryInfo
from shared.capabilities import CATALOGUE, KIND_OF_CATEGORY, TARGET_TYPES, is_available

router = APIRouter(prefix="/api/v1")


@router.get("/asset-categories")
def list_categories(user: CurrentUser) -> list[CategoryInfo]:
    """The same for everyone signed in: it says what the platform can do, not who has what."""
    return [
        CategoryInfo(
            category=category,
            kind=KIND_OF_CATEGORY[category],
            target_types=list(TARGET_TYPES[category]),
            assessments=[
                AssessmentInfo(
                    name=item.name,
                    approach=item.approach,
                    scan_type=item.scan_type,
                    available=is_available(category, item),
                )
                for item in assessments
            ],
        )
        for category, assessments in CATALOGUE.items()
    ]
