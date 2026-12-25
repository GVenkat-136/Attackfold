"""Which connected repository, if any, an Asset's address refers to."""

import uuid
from dataclasses import dataclass
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from shared.db import GitHubConnection


@dataclass
class ConnectedRepository:
    installation_id: int
    repository_id: int
    private: bool


def full_name(target: str) -> str | None:
    url = urlsplit(target)
    if url.netloc != "github.com":
        return None
    parts = url.path.strip("/").removesuffix(".git").split("/")
    return "/".join(parts).lower() if len(parts) == 2 else None


def connected_repository(db: Session, hub_id: uuid.UUID, target: str) -> ConnectedRepository | None:
    """Looks only at this Hub's own connections."""
    name = full_name(target)
    if name is None:
        return None
    query = select(GitHubConnection).where(GitHubConnection.hub_id == hub_id)
    for connection in db.scalars(query):
        for repository in connection.repositories:
            if repository["name"].lower() == name:
                return ConnectedRepository(
                    connection.installation_id, repository["id"], repository["private"]
                )
    return None
