import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import CurrentUser, Database, require_same_origin
from app.schemas.findings import FindingEventView, StatusChange
from app.schemas.sweeps import FindingDetail
from app.services import findings

router = APIRouter(prefix="/api/v1/findings")


@router.post("/status", status_code=204, dependencies=[Depends(require_same_origin)])
def change_status(body: StatusChange, user: CurrentUser, db: Database) -> None:
    try:
        findings.change_status(db, user, body)
    except findings.Changed as error:
        raise HTTPException(409, "Someone else changed this. Reload to see the latest.") from error


@router.get("/{finding_id}")
def read_finding(finding_id: uuid.UUID, user: CurrentUser, db: Database) -> FindingDetail:
    return findings.describe(db, user, finding_id)


@router.get("/{finding_id}/events")
def read_history(finding_id: uuid.UUID, user: CurrentUser, db: Database) -> list[FindingEventView]:
    return findings.history(db, user, finding_id)
