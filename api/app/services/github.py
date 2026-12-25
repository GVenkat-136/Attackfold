import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.integrations.github import Installation
from app.schemas.github import AccountChoice, Connection, RepositoryOption
from app.services.audit import record
from shared.db import BranchLookup, GitHubConnection, GitHubState, Scope

STATE_LIFETIME = timedelta(minutes=10)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_state(db: Session, user_id: uuid.UUID, hub_id: uuid.UUID) -> str:
    now = datetime.now(UTC)
    db.execute(delete(GitHubState).where(GitHubState.expires_at < now))
    token = secrets.token_urlsafe(32)
    db.add(
        GitHubState(
            hub_id=hub_id, user_id=user_id, token_hash=_hash(token), expires_at=now + STATE_LIFETIME
        )
    )
    db.commit()
    return token


def use_state(db: Session, user_id: uuid.UUID, token: str) -> GitHubState | None:
    """Takes a state once, and only for the person it was made for."""
    state = db.scalar(
        select(GitHubState).where(GitHubState.token_hash == _hash(token)).with_for_update()
    )
    if (
        state is None
        or state.used
        or state.user_id != user_id
        or state.expires_at < datetime.now(UTC)
    ):
        db.rollback()
        return None
    state.used = True
    db.commit()
    return state


def connect(db: Session, user_id: uuid.UUID, hub_id: uuid.UUID, found: Installation) -> None:
    connection = db.scalar(
        select(GitHubConnection).where(
            GitHubConnection.hub_id == hub_id,
            GitHubConnection.installation_id == found.installation_id,
        )
    )
    if connection is None:
        connection = GitHubConnection(hub_id=hub_id, installation_id=found.installation_id)
        db.add(connection)
    connection.account = found.account[:100]
    connection.connected_by = user_id
    connection.repositories = [item.model_dump() for item in found.repositories]
    db.flush()
    detail = {"account": connection.account, "repositories": str(len(found.repositories))}
    record(db, user_id, "github.connected", "hub", hub_id, detail)
    db.commit()


def reconcile(
    db: Session, user_id: uuid.UUID, hub_id: uuid.UUID, found: list[Installation]
) -> None:
    """Brings this person's connections in line with what GitHub lets them open now.

    Access they have lost must not stay usable. Connections another Owner made are
    left alone, since this list says nothing about what that person can open.
    """
    current = {item.installation_id: item for item in found}
    query = select(GitHubConnection).where(
        GitHubConnection.hub_id == hub_id, GitHubConnection.connected_by == user_id
    )
    for connection in db.scalars(query).all():
        installation = current.get(connection.installation_id)
        if installation is None:
            detail = {"account": connection.account, "reason": "access lost"}
            record(db, user_id, "github.disconnected", "hub", hub_id, detail)
            _forget_branches(db, hub_id)
            db.delete(connection)
        else:
            connection.repositories = [item.model_dump() for item in installation.repositories]
    db.commit()


def _forget_branches(db: Session, hub_id: uuid.UUID) -> None:
    """Branch names read with access the Hub no longer has are not kept."""
    scopes = select(Scope.id).where(Scope.hub_id == hub_id)
    db.execute(delete(BranchLookup).where(BranchLookup.scope_id.in_(scopes)))


def offer(db: Session, state: GitHubState, found: list[Installation]) -> None:
    state.choices = [item.model_dump() for item in found]
    state.expires_at = datetime.now(UTC) + STATE_LIFETIME
    db.commit()


def _offered(
    db: Session, user_id: uuid.UUID, hub_id: uuid.UUID, choice_id: uuid.UUID
) -> tuple[GitHubState, list[Installation]] | None:
    state = db.get(GitHubState, choice_id, with_for_update=True)
    if (
        state is None
        or state.choices is None
        or (state.user_id, state.hub_id) != (user_id, hub_id)
        or state.expires_at < datetime.now(UTC)
    ):
        return None
    return state, [Installation.model_validate(item) for item in state.choices]


def choices(
    db: Session, user_id: uuid.UUID, hub_id: uuid.UUID, choice_id: uuid.UUID
) -> list[AccountChoice] | None:
    offered = _offered(db, user_id, hub_id, choice_id)
    db.rollback()
    if offered is None:
        return None
    return [
        AccountChoice(
            installation_id=item.installation_id,
            account=item.account,
            repository_count=len(item.repositories),
        )
        for item in offered[1]
    ]


def choose(
    db: Session, user_id: uuid.UUID, hub_id: uuid.UUID, choice_id: uuid.UUID, installation_id: int
) -> bool:
    offered = _offered(db, user_id, hub_id, choice_id)
    found = next(
        (item for item in offered[1] if item.installation_id == installation_id), None
    ) if offered else None  # fmt: skip
    if offered is None or found is None:
        db.rollback()
        return False
    db.delete(offered[0])
    connect(db, user_id, hub_id, found)
    return True


def connections(db: Session, hub_id: uuid.UUID) -> list[Connection]:
    query = (
        select(GitHubConnection)
        .where(GitHubConnection.hub_id == hub_id)
        .order_by(GitHubConnection.account)
    )
    return [
        Connection(
            id=item.id,
            account=item.account,
            repository_count=len(item.repositories),
            updated_at=item.updated_at,
        )
        for item in db.scalars(query)
    ]


def disconnect(
    db: Session, user_id: uuid.UUID, hub_id: uuid.UUID, connection_id: uuid.UUID
) -> bool:
    connection = db.get(GitHubConnection, connection_id)
    if connection is None or connection.hub_id != hub_id:
        return False
    record(db, user_id, "github.disconnected", "hub", hub_id, {"account": connection.account})
    _forget_branches(db, hub_id)
    db.delete(connection)
    db.commit()
    return True


def repository_options(db: Session, hub_id: uuid.UUID) -> list[RepositoryOption]:
    query = select(GitHubConnection).where(GitHubConnection.hub_id == hub_id)
    found = {
        item["name"]: RepositoryOption(
            name=item["name"], private=item["private"], url=f"https://github.com/{item['name']}"
        )
        for connection in db.scalars(query)
        for item in connection.repositories
    }
    return [found[name] for name in sorted(found, key=str.lower)]
