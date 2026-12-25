import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse

from app.auth.dependencies import CurrentUser, Database, Settings, require_same_origin
from app.core.logging import GITHUB_CALLBACK_PATH
from app.core.permissions import HubAccess, hub_access, not_found, require, scope_access
from app.core.settings import ApiSettings
from app.integrations.github import GitHubClient, GitHubError, get_github
from app.schemas.github import (
    AccountChoice,
    Choice,
    ConnectRequest,
    GitHubStatus,
    Redirect,
    RepositoryOption,
)
from app.services import github
from shared.db import Role

router = APIRouter()
logger = logging.getLogger(__name__)
SAME_ORIGIN = [Depends(require_same_origin)]
GitHub = Annotated[GitHubClient | None, Depends(get_github)]


def owner(db: Database, user: CurrentUser, hub_id: uuid.UUID) -> HubAccess:
    access = hub_access(db, user, hub_id)
    require(access.role is Role.OWNER, "Only a Hub Owner can manage integrations.")
    return access


@router.get("/api/v1/hubs/{hub_id}/github")
def status(hub_id: uuid.UUID, user: CurrentUser, db: Database, client: GitHub) -> GitHubStatus:
    owner(db, user, hub_id)
    return GitHubStatus(configured=client is not None, connections=github.connections(db, hub_id))


@router.post("/api/v1/hubs/{hub_id}/github/connect", dependencies=SAME_ORIGIN)
def start_connect(
    hub_id: uuid.UUID, body: ConnectRequest, user: CurrentUser, db: Database, client: GitHub
) -> Redirect:
    owner(db, user, hub_id)
    if client is None:
        raise HTTPException(503, "GitHub is not set up on this server yet.")
    state = github.new_state(db, user.id, hub_id)
    return Redirect(url=client.install_url(state) if body.install else client.authorize_url(state))


def back(settings: ApiSettings, path: str) -> RedirectResponse:
    """Always our own web app, so there is no open redirect."""
    return RedirectResponse(f"{settings.app_base_url.rstrip('/')}{path}", status_code=303)


@router.get(GITHUB_CALLBACK_PATH)
def callback(
    user: CurrentUser,
    db: Database,
    settings: Settings,
    client: GitHub,
    state: str = "",
    code: str = "",
    installation_id: int | None = None,
    setup_action: str = "",
) -> RedirectResponse:
    # A visit that did not start from our Connect button changes nothing.
    trip = github.use_state(db, user.id, state) if state else None
    if trip is None or client is None:
        return back(settings, "/")
    # Checked again: the role may have changed while they were away.
    owner(db, user, trip.hub_id)
    page = f"/hubs/{trip.hub_id}/integrations"
    if setup_action == "request":
        return back(settings, f"{page}?github=requested")
    if not code:
        return back(settings, f"{page}?github=failed")
    try:
        found = client.installations_for(code)
    except GitHubError as error:
        logger.warning("Connecting GitHub failed: %s", error)
        return back(settings, f"{page}?github=failed")
    github.reconcile(db, user.id, trip.hub_id, found)
    if installation_id is not None:
        # The number in the address is only a claim. GitHub's list is what counts.
        found = [item for item in found if item.installation_id == installation_id]
        if not found:
            return back(settings, f"{page}?github=not_yours")
    if not found:
        fresh = github.new_state(db, user.id, trip.hub_id)
        return RedirectResponse(client.install_url(fresh), status_code=303)
    if len(found) > 1:
        github.offer(db, trip, found)
        return back(settings, f"{page}?choose={trip.id}")
    github.connect(db, user.id, trip.hub_id, found[0])
    return back(settings, f"{page}?github=connected")


@router.get("/api/v1/hubs/{hub_id}/github/choices/{choice_id}")
def read_choices(
    hub_id: uuid.UUID, choice_id: uuid.UUID, user: CurrentUser, db: Database
) -> list[AccountChoice]:
    owner(db, user, hub_id)
    offered = github.choices(db, user.id, hub_id, choice_id)
    if offered is None:
        raise not_found()
    return offered


@router.post(
    "/api/v1/hubs/{hub_id}/github/choices/{choice_id}", status_code=204, dependencies=SAME_ORIGIN
)
def choose_account(
    hub_id: uuid.UUID, choice_id: uuid.UUID, body: Choice, user: CurrentUser, db: Database
) -> None:
    owner(db, user, hub_id)
    if not github.choose(db, user.id, hub_id, choice_id, body.installation_id):
        raise not_found()


@router.delete(
    "/api/v1/hubs/{hub_id}/github/{connection_id}", status_code=204, dependencies=SAME_ORIGIN
)
def disconnect(
    hub_id: uuid.UUID, connection_id: uuid.UUID, user: CurrentUser, db: Database
) -> None:
    owner(db, user, hub_id)
    if not github.disconnect(db, user.id, hub_id, connection_id):
        raise not_found()


@router.get("/api/v1/scopes/{scope_id}/repositories")
def repositories(scope_id: uuid.UUID, user: CurrentUser, db: Database) -> list[RepositoryOption]:
    access = scope_access(db, user, scope_id)
    require(access.can_manage_assets, "Your role in this Scope is read only.")
    return github.repository_options(db, access.hub.id)
