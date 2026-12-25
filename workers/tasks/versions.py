import logging
import uuid
from datetime import UTC, datetime

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from shared.db import Asset, Scope, VersionList
from shared.sweeps import VERSIONS_TASK_NAME, clone_url, valid_version
from workers.app import app
from workers.database import get_engine
from workers.integrations.github import token_for
from workers.sandbox import docker

logger = logging.getLogger(__name__)


class Names(BaseModel):
    branches: list[str]
    tags: list[str]


def execute(db: Session, target_id: uuid.UUID) -> None:
    listing = db.scalar(select(VersionList).where(VersionList.target_id == target_id))
    if listing is None:
        return
    asked = (listing.target, listing.requested_at)
    url = clone_url(listing.target)
    try:
        if url is None:
            raise docker.SandboxError("This repository cannot be read yet.")
        # Unique, so a second request cannot remove the first one's containers.
        hub_id = db.scalars(
            select(Scope.hub_id)
            .join(Asset, Asset.scope_id == Scope.id)
            .where(Asset.id == listing.asset_id)
        ).one()
        token = token_for(db, hub_id, listing.target)
        output = docker.repository_versions(f"v{uuid.uuid4().hex[:15]}", url, token)
        names = Names.model_validate_json(output)
        # Repository names are untrusted. Keep only ones we would accept back.
        branches = sorted(filter(valid_version, names.branches))
        tags = sorted(filter(valid_version, names.tags), reverse=True)
        problem = None
    except docker.SandboxError as error:
        branches, tags, problem = None, None, str(error)
    except Exception as error:  # noqa: BLE001 - the listing must always end
        logger.error("Listing for %s failed with %s", target_id, type(error).__name__)
        branches, tags, problem = None, None, "We could not read the branches and tags."
    # Reading takes a while. A newer request, perhaps for another address, wins.
    db.refresh(listing, with_for_update=True)
    if (listing.target, listing.requested_at) != asked:
        db.rollback()
        return
    if branches is not None and tags is not None:
        listing.branches, listing.tags = branches, tags
    listing.error = problem
    listing.listed_at = datetime.now(UTC)
    db.commit()


@app.task(name=VERSIONS_TASK_NAME, soft_time_limit=360, time_limit=420, ignore_result=True)  # type: ignore[untyped-decorator]
def list_versions(target_id: str) -> None:
    with Session(get_engine()) as db:
        execute(db, uuid.UUID(target_id))
