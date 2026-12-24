"""Every route, tried as each kind of person."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.settings import ApiSettings
from app.models import AuditLog, Hub, HubMember, Role, User
from app.services.accounts import sign_in_google
from app.services.sessions import start_session
from conftest import APP_URL

ORIGIN = {"origin": APP_URL}
HUBS = "/api/v1/hubs"
SCOPES = "/api/v1/scopes"


class World:
    """One Hub with a Scope, plus a person of each kind."""

    def __init__(self, client: TestClient, db: Session, settings: ApiSettings) -> None:
        self.client, self.db, self.settings = client, db, settings
        self.people = {
            name: sign_in_google(db, name, f"{name}@example.com", name.title())
            for name in ("owner", "operator", "auditor", "bystander", "outsider")
        }
        self.hub = db.scalar(select(HubMember.hub_id).where(HubMember.user_id == self.id("owner")))
        for name, role in (
            ("operator", Role.OPERATOR),
            ("auditor", Role.AUDITOR),
            ("bystander", Role.OPERATOR),
        ):
            db.add(HubMember(hub_id=self.hub, user_id=self.id(name), role=role))
        db.commit()
        self.act_as("owner")
        self.scope = self.send("post", f"{HUBS}/{self.hub}/scopes", name="Web App").json()["id"]
        for name in ("operator", "auditor"):
            self.send("put", f"{SCOPES}/{self.scope}/members/{self.id(name)}", role=name)

    def id(self, name: str) -> uuid.UUID:
        return self.people[name].id

    def act_as(self, name: str) -> None:
        self.client.cookies.clear()
        token = start_session(self.db, self.settings, self.id(name))
        self.client.cookies.set("attackfold_session", token)

    def send(self, method: str, path: str, **body: str):  # type: ignore[no-untyped-def]
        return self.client.request(method.upper(), path, json=body or None, headers=ORIGIN)


@pytest.fixture
def world(client: TestClient, db: Session, settings: ApiSettings) -> World:
    return World(client, db, settings)


def routes(w: World) -> list[tuple[str, str, dict[str, str]]]:
    member = f"{SCOPES}/{w.scope}/members/{w.id('bystander')}"
    return [
        ("get", f"{HUBS}/{w.hub}", {}),
        ("patch", f"{HUBS}/{w.hub}", {"name": "New Hub Name"}),
        ("get", f"{HUBS}/{w.hub}/members", {}),
        ("get", f"{HUBS}/{w.hub}/scopes", {}),
        ("post", f"{HUBS}/{w.hub}/scopes", {"name": "Another"}),
        ("get", f"{SCOPES}/{w.scope}", {}),
        ("patch", f"{SCOPES}/{w.scope}", {"name": "Renamed"}),
        ("get", f"{SCOPES}/{w.scope}/members", {}),
        ("put", member, {"role": "auditor"}),
        ("delete", member, {}),
    ]


# One status per route above, in the same order.
EXPECTED = {
    "owner": [200, 200, 200, 200, 201, 200, 200, 200, 204, 204],
    "operator": [200, 403, 403, 200, 201, 200, 200, 403, 403, 403],
    "auditor": [200, 403, 403, 200, 403, 200, 403, 403, 403, 403],
    "bystander": [200, 403, 403, 200, 201, 403, 403, 403, 403, 403],
    "outsider": [404, 404, 404, 404, 404, 404, 404, 404, 404, 404],
}


@pytest.mark.parametrize("person", EXPECTED)
def test_permissions_on_every_route(world: World, person: str) -> None:
    world.act_as(person)
    actual = [world.send(method, path, **body).status_code for method, path, body in routes(world)]
    assert actual == EXPECTED[person]


def test_signed_out_and_cross_site_requests_are_refused(world: World) -> None:
    for method, path, body in routes(world):
        if method != "get":
            evil = world.client.request(
                method.upper(), path, json=body or None, headers={"origin": "https://evil.example"}
            )
            assert evil.status_code == 403
    world.client.cookies.clear()
    for method, path, body in routes(world):
        assert world.send(method, path, **body).status_code == 401


def test_only_added_scopes_are_listed(world: World) -> None:
    for person, names in (("owner", ["Web App"]), ("operator", ["Web App"]), ("bystander", [])):
        world.act_as(person)
        listed = world.client.get(f"{HUBS}/{world.hub}/scopes").json()
        assert [scope["name"] for scope in listed] == names


def test_no_access_message_names_the_owner(world: World) -> None:
    world.act_as("bystander")
    detail = world.client.get(f"{SCOPES}/{world.scope}").json()["detail"]
    assert detail == "You are not a member of this Scope. Ask Owner to add you."


def test_the_scope_role_replaces_the_hub_role(world: World) -> None:
    path = f"{SCOPES}/{world.scope}/members/{world.id('auditor')}"
    assert world.send("put", path, role="operator").status_code == 204
    world.act_as("auditor")
    assert world.send("patch", f"{SCOPES}/{world.scope}", name="By Auditor").status_code == 200


def test_one_hubs_scope_cannot_be_reached_from_another(world: World) -> None:
    world.act_as("outsider")
    mine = world.client.get(HUBS).json()[0]["id"]
    assert world.client.get(f"{HUBS}/{mine}/scopes").json() == []
    assert world.client.get(f"{SCOPES}/{world.scope}").status_code == 404


def test_only_hub_members_can_be_added_and_hub_owners_are_fixed(world: World) -> None:
    base = f"{SCOPES}/{world.scope}/members"
    assert world.send("put", f"{base}/{world.id('outsider')}", role="owner").status_code == 404
    assert world.send("put", f"{base}/{world.id('owner')}", role="auditor").status_code == 409
    assert world.send("delete", f"{base}/{world.id('owner')}").status_code == 409


def test_a_scope_owner_who_is_not_hub_owner_can_manage(world: World) -> None:
    world.send("put", f"{SCOPES}/{world.scope}/members/{world.id('operator')}", role="owner")
    world.act_as("operator")
    assert world.client.get(f"{HUBS}/{world.hub}/members").status_code == 200
    members = world.client.get(f"{SCOPES}/{world.scope}/members").json()
    assert {m["name"]: m["role"] for m in members} == {
        "Owner": "owner",
        "Operator": "owner",
        "Auditor": "auditor",
    }


@pytest.mark.parametrize("name", ["", "   ", "x" * 101, "a\x00b", "line\nbreak"])
def test_bad_names_are_rejected(world: World, name: str) -> None:
    assert world.send("post", f"{HUBS}/{world.hub}/scopes", name=name).status_code == 422


def test_duplicate_scope_names_are_refused(world: World) -> None:
    path = f"{HUBS}/{world.hub}/scopes"
    assert world.send("post", path, name="Web App").status_code == 409
    other = world.send("post", path, name="API").json()["id"]
    assert world.send("patch", f"{SCOPES}/{other}", name="Web App").status_code == 409


def test_changes_are_audited(world: World) -> None:
    world.send("delete", f"{SCOPES}/{world.scope}/members/{world.id('auditor')}")
    actions = set(world.db.scalars(select(AuditLog.action)))
    assert {"scope.created", "scope.member_added", "scope.member_removed"} <= actions


def test_extra_hubs_share_the_first_trial(world: World) -> None:
    first = world.client.get(HUBS).json()[0]
    second = world.send("post", HUBS, name="Side Project").json()
    assert (second["plan"], second["trial_ends_at"]) == ("pro", first["trial_ends_at"])
    assert second["role"] == "owner"


def test_an_ended_trial_shows_free_and_cannot_be_restarted(world: World) -> None:
    past = datetime.now(UTC) - timedelta(days=1)
    world.db.execute(update(Hub).values(trial_ends_at=past))
    world.db.commit()
    assert world.client.get(HUBS).json()[0]["plan"] == "free"
    created = world.send("post", HUBS, name="Again").json()
    assert (created["plan"], created["trial_ends_at"]) == ("free", None)
    assert world.db.scalar(select(User.id).limit(1)) is not None
