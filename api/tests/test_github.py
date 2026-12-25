"""Connecting GitHub: who may, what a connection opens, and what a forged visit cannot do."""

# Fixtures imported from another test file look like redefinitions.
# ruff: noqa: F401, F811
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import select, update

from app.integrations.github import GitHubClient, GitHubError, Installation, Repository, get_github
from app.main import app
from shared.db import AuditLog, GitHubConnection, GitHubState
from shared.github import connected_repository
from test_assets import FakeQueue, call
from test_hubs_and_scopes import HUBS, SCOPES, World
from test_sweeps import add_asset, queue, run, sandbox, start, world
from workers.tasks import sweeps as worker

CALLBACK = "/api/v1/integrations/github/callback"


def installation(number: int = 7, account: str = "acme", *names: str) -> Installation:
    listed = names or ("acme/shop",)
    return Installation(
        installation_id=number,
        account=account,
        repositories=[
            Repository(id=100 + at, name=name, private=True) for at, name in enumerate(listed)
        ],
    )


class FakeGitHub(GitHubClient):
    def __init__(self) -> None:
        super().__init__("client", "secret", "attackfold-test")
        self.found: list[Installation] = [installation()]
        self.fails = False

    def installations_for(self, code: str) -> list[Installation]:
        if self.fails:
            raise GitHubError("boom")
        return self.found


@pytest.fixture
def fake() -> Iterator[FakeGitHub]:
    client = FakeGitHub()
    app.dependency_overrides[get_github] = lambda: client
    yield client
    app.dependency_overrides.pop(get_github, None)


def connect_state(w: World, **body: object) -> str:
    response = call(w, "POST", f"{HUBS}/{w.hub}/github/connect", body)
    assert response.status_code == 200, response.text
    return str(parse_qs(urlsplit(response.json()["url"]).query)["state"][0])


def come_back(w: World, state: str, extra: str = "&code=abc"):  # type: ignore[no-untyped-def]
    return w.client.get(f"{CALLBACK}?state={state}{extra}", follow_redirects=False)


def connections(w: World) -> list[GitHubConnection]:
    w.db.expire_all()
    return list(w.db.scalars(select(GitHubConnection)))


@pytest.mark.parametrize("person", ["operator", "auditor", "bystander", "outsider"])
def test_only_a_hub_owner_manages_the_connection(
    world: World, fake: FakeGitHub, person: str
) -> None:
    come_back(world, connect_state(world))
    [connection] = connections(world)
    world.act_as(person)
    base = f"{HUBS}/{world.hub}/github"
    responses = [
        world.client.get(base),
        call(world, "POST", f"{base}/connect", {}),
        call(world, "DELETE", f"{base}/{connection.id}"),
        world.client.get(f"{base}/choices/{uuid.uuid4()}"),
    ]
    assert {r.status_code for r in responses} == {404 if person == "outsider" else 403}
    assert len(connections(world)) == 1


def test_connecting_stores_the_repositories_and_no_token(world: World, fake: FakeGitHub) -> None:
    response = come_back(world, connect_state(world))
    assert response.headers["location"].endswith(f"/hubs/{world.hub}/integrations?github=connected")
    [connection] = connections(world)
    assert (connection.account, connection.installation_id) == ("acme", 7)
    assert set(connection.repositories[0]) == {"id", "name", "private"}
    assert "github.connected" in set(world.db.scalars(select(AuditLog.action)))


def test_a_state_works_once_for_the_person_it_was_made_for(world: World, fake: FakeGitHub) -> None:
    state = connect_state(world)
    world.act_as("operator")
    come_back(world, state)
    come_back(world, "made-up")
    assert connections(world) == []
    world.act_as("owner")
    come_back(world, state)
    fake.found = [installation(8, "other")]
    come_back(world, state)
    assert [c.account for c in connections(world)] == ["acme"]


def test_an_old_state_is_refused(world: World, fake: FakeGitHub) -> None:
    state = connect_state(world)
    world.db.execute(
        update(GitHubState).values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
    )
    world.db.commit()
    come_back(world, state)
    assert connections(world) == []


def test_an_installation_number_from_the_address_is_checked(world: World, fake: FakeGitHub) -> None:
    response = come_back(world, connect_state(world), "&code=abc&installation_id=999")
    assert "github=not_yours" in response.headers["location"]
    assert connections(world) == []


def test_with_several_accounts_the_owner_chooses(world: World, fake: FakeGitHub) -> None:
    fake.found = [installation(7, "acme"), installation(8, "me", "me/diary")]
    location = come_back(world, connect_state(world)).headers["location"]
    choice = parse_qs(urlsplit(location).query)["choose"][0]
    assert connections(world) == []
    path = f"{HUBS}/{world.hub}/github/choices/{choice}"
    assert [c["account"] for c in world.client.get(path).json()] == ["acme", "me"]
    assert call(world, "POST", path, {"installation_id": 999}).status_code == 404
    assert call(world, "POST", path, {"installation_id": 8}).status_code == 204
    assert [c.account for c in connections(world)] == ["me"]
    # The offer is gone once used.
    assert call(world, "POST", path, {"installation_id": 7}).status_code == 404


def test_no_installation_yet_leads_to_installing_and_a_failure_is_reported(
    world: World, fake: FakeGitHub
) -> None:
    fake.found = []
    location = come_back(world, connect_state(world)).headers["location"]
    assert location.startswith("https://github.com/apps/attackfold-test/installations/new?state=")
    fake.fails = True
    assert "github=failed" in come_back(world, connect_state(world)).headers["location"]


def test_repositories_are_offered_to_people_who_can_add_assets(
    world: World, fake: FakeGitHub
) -> None:
    come_back(world, connect_state(world))
    path = f"{SCOPES}/{world.scope}/repositories"
    for person, status in (("operator", 200), ("auditor", 403), ("bystander", 403)):
        world.act_as(person)
        assert world.client.get(path).status_code == status
    world.act_as("operator")
    assert world.client.get(path).json() == [
        {"name": "acme/shop", "private": True, "url": "https://github.com/acme/shop"}
    ]


def test_only_this_hubs_connections_are_ever_used(world: World, fake: FakeGitHub) -> None:
    come_back(world, connect_state(world))
    [connection] = connections(world)
    hub = connection.hub_id
    target = "https://github.com/Acme/Shop.git"
    found = connected_repository(world.db, hub, target)
    assert found and (found.installation_id, found.repository_id) == (7, 100)
    assert connected_repository(world.db, uuid.uuid4(), target) is None
    assert connected_repository(world.db, hub, "https://github.com/acme/other") is None
    assert connected_repository(world.db, hub, "https://gitlab.com/acme/shop") is None


def test_a_sweep_of_a_private_repository_gets_a_token_until_disconnected(
    world: World,
    fake: FakeGitHub,
    sandbox: dict[str, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asked: list[tuple[int, int]] = []

    def token(installation_id: int, repository_id: int) -> str:
        asked.append((installation_id, repository_id))
        return "short-lived"

    monkeypatch.setattr("workers.integrations.github.installation_token", token)
    come_back(world, connect_state(world))
    asset = add_asset(world)
    run(world, start(world, asset).json()[0]["id"])
    assert (sandbox["token"], asked) == ("short-lived", [(7, 100)])
    [connection] = connections(world)
    assert call(world, "DELETE", f"{HUBS}/{world.hub}/github/{connection.id}").status_code == 204
    run(world, start(world, asset).json()[0]["id"])
    assert sandbox["token"] is None


def test_refreshing_drops_access_that_has_been_lost(world: World, fake: FakeGitHub) -> None:
    fake.found = [installation(7, "acme", "acme/shop", "acme/site")]
    come_back(world, connect_state(world))
    fake.found = [installation(7, "acme", "acme/site")]
    come_back(world, connect_state(world))
    [connection] = connections(world)
    assert [r["name"] for r in connection.repositories] == ["acme/site"]
    # The whole account is gone, and several others are offered instead.
    fake.found = [installation(8, "a"), installation(9, "b")]
    come_back(world, connect_state(world))
    assert connections(world) == []
    # A failure says nothing about access, so nothing is removed.
    fake.found = [installation(7)]
    come_back(world, connect_state(world))
    fake.fails = True
    come_back(world, connect_state(world))
    assert [c.installation_id for c in connections(world)] == [7]
