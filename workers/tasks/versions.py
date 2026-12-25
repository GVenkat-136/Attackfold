import logging
import uuid
from datetime import UTC, datetime

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from shared.db import Asset, BranchLookup, Scope, VersionList
from shared.sweeps import BRANCHES_TASK_NAME, VERSIONS_TASK_NAME, clone_url, valid_version
from workers.app import app
from workers.database import get_engine
from workers.integrations.github import token_for
from workers.sandbox import docker

logger = logging.getLogger(__name__)


class Names(BaseModel):
    branches: list[str]
    tags: list[str]


def _read(db: Session, scope_id: uuid.UUID, address: str) -> tuple[Names | None, str | None]:
    """The names, or why they could not be read. Every outcome ends the listing."""
    url = clone_url(address)
    try:
        if url is None:
            raise docker.SandboxError("This repository cannot be read yet.")
        hub_id = db.scalars(select(Scope.hub_id).where(Scope.id == scope_id)).one()
        token = token_for(db, hub_id, address)
        # Unique, so a second request cannot remove the first one's containers.
        output = docker.repository_versions(f"v{uuid.uuid4().hex[:15]}", url, token)
        names = Names.model_validate_json(output)
    except docker.SandboxError as error:
        return None, str(error)
    except Exception as error:  # noqa: BLE001 - the listing must always end
        logger.error("Listing failed with %s", type(error).__name__)
        return None, "We could not read the branches and tags."
    # Repository names are untrusted. Keep only ones we would accept back.
    return Names(
        branches=sorted(filter(valid_version, names.branches)),
        tags=sorted(filter(valid_version, names.tags), reverse=True),
    ), None


def execute(db: Session, target_id: uuid.UUID) -> None:
    listing = db.scalar(select(VersionList).where(VersionList.target_id == target_id))
    if listing is None:
        return
    asked = (listing.target, listing.requested_at)
    scope_id = db.scalars(select(Asset.scope_id).where(Asset.id == listing.asset_id)).one()
    names, problem = _read(db, scope_id, listing.target)
    # Reading takes a while. A newer request, perhaps for another address, wins.
    db.refresh(listing, with_for_update=True)
    if (listing.target, listing.requested_at) != asked:
        db.rollback()
        return
    if names is not None:
        listing.branches, listing.tags = names.branches, names.tags
    listing.error = problem
    listing.listed_at = datetime.now(UTC)
    db.commit()


def execute_lookup(db: Session, lookup_id: uuid.UUID) -> None:
    lookup = db.get(BranchLookup, lookup_id)
    if lookup is None:
        return
    asked = lookup.requested_at
    names, problem = _read(db, lookup.scope_id, lookup.url)
    db.refresh(lookup, with_for_update=True)
    if lookup.requested_at != asked:
        db.rollback()  # A newer request will answer.
        return
    # A failed read keeps nothing: access may have been taken away.
    lookup.branches = names.branches if names is not None else []
    lookup.error = problem
    lookup.listed_at = datetime.now(UTC)
    db.commit()


@app.task(name=VERSIONS_TASK_NAME, soft_time_limit=360, time_limit=420, ignore_result=True)  # type: ignore[untyped-decorator]
def list_versions(target_id: str) -> None:
    with Session(get_engine()) as db:
        execute(db, uuid.UUID(target_id))


@app.task(name=BRANCHES_TASK_NAME, soft_time_limit=360, time_limit=420, ignore_result=True)  # type: ignore[untyped-decorator]
def look_up_branches(lookup_id: str) -> None:
    with Session(get_engine()) as db:
        execute_lookup(db, uuid.UUID(lookup_id))
