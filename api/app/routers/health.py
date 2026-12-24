from fastapi import APIRouter

from app.schemas.health import HealthResponse

router = APIRouter()


# Public on purpose: no sign-in, and it returns no data about any Hub.
@router.get("/health")
def health() -> HealthResponse:
    return HealthResponse(status="ok")
