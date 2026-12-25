"""What a Scope says about its project, and where an Asset runs."""

# Fixtures imported from another test file look like redefinitions.
# ruff: noqa: F401, F811
from typing import Any

import pytest

from test_assets import call
from test_hubs_and_scopes import HUBS, SCOPES, World
from test_sweeps import REPO, queue, world

DETAILS = {
    "description": "  The online shop.\x00 ",
    "criticality": "high",
    "lifecycle": "live",
    "data_types": ["personal", "payment", "personal"],
    "compliance": ["pci_dss"],
    "tags": [" web ", "Web", "", "retail"],
}
WEB = {
    "name": "Site",
    "kind": "web_app",
    "target": "https://shop.example.com",
    "scan_types": ["dynamic"],
}


def change(w: World, **body: object):  # type: ignore[no-untyped-def]
    name = w.client.get(f"{SCOPES}/{w.scope}").json()["name"]
    return call(w, "PATCH", f"{SCOPES}/{w.scope}", {"name": name, **body})


def scope(w: World) -> dict[str, Any]:
    return w.client.get(f"{SCOPES}/{w.scope}").json()  # type: ignore[no-any-return]


def test_only_a_name_is_needed(world: World) -> None:
    created = call(world, "POST", f"{HUBS}/{world.hub}/scopes", {"name": "Bare"})
    assert created.status_code == 201
    body = created.json()
    assert (body["criticality"], body["data_types"], body["description"]) == (None, [], "")


def test_details_are_saved_tidied_and_logged(world: World) -> None:
    created = call(world, "POST", f"{HUBS}/{world.hub}/scopes", {"name": "Shop", **DETAILS})
    body = created.json()
    assert body["description"] == "The online shop."
    assert body["data_types"] == ["personal", "payment"]
    assert body["tags"] == ["Web", "retail"]
    listed = world.client.get(f"{HUBS}/{world.hub}/scopes").json()
    assert {item["name"]: item["criticality"] for item in listed}["Shop"] == "high"


def test_a_change_leaves_out_what_it_does_not_mention(world: World) -> None:
    assert change(world, **DETAILS).status_code == 200
    assert change(world, criticality="low").status_code == 200
    body = scope(world)
    assert (body["criticality"], body["lifecycle"], body["compliance"]) == (
        "low",
        "live",
        ["pci_dss"],
    )
    messages = [e["message"] for e in world.client.get(f"{HUBS}/{world.hub}/activity").json()]
    assert messages[0] == "Updated the details of the Scope Web App"
    assert not any(m.startswith("Renamed") for m in messages)


@pytest.mark.parametrize(
    "bad",
    [
        {"data_types": ["none", "health"]},
        {"criticality": "extreme"},
        {"tags": ["x" * 31]},
        {"tags": [str(n) for n in range(11)]},
        {"description": "x" * 1001},
    ],
)
def test_bad_details_are_refused(world: World, bad: dict[str, object]) -> None:
    assert change(world, **bad).status_code == 422


@pytest.mark.parametrize(
    ("person", "status"), [("operator", 200), ("auditor", 403), ("bystander", 403)]
)
def test_who_may_change_details(world: World, person: str, status: int) -> None:
    world.act_as(person)
    body = {"name": "Web App", "criticality": "high"}
    assert call(world, "PATCH", f"{SCOPES}/{world.scope}", body).status_code == status
    assert world.client.get(f"{SCOPES}/{world.scope}/contacts").status_code == status


def test_the_contact_is_someone_in_the_scope(world: World) -> None:
    assert change(world, contact_id=str(world.id("outsider"))).status_code == 409
    assert change(world, contact_id=str(world.id("bystander"))).status_code == 409
    assert change(world, contact_id=str(world.id("operator"))).status_code == 200
    assert scope(world)["contact_name"] == "Operator"
    path = f"{SCOPES}/{world.scope}/members/{world.id('operator')}"
    assert call(world, "DELETE", path).status_code == 204
    assert scope(world)["contact_id"] is None


def test_assets_say_where_they_run_and_repositories_have_no_exposure(world: World) -> None:
    path = f"{SCOPES}/{world.scope}/assets"
    place = {"environment": "production", "exposure": "internet"}
    web = call(world, "POST", path, {**WEB, **place}).json()
    assert (web["environment"], web["exposure"]) == ("production", "internet")
    repo = call(world, "POST", path, {**REPO, **place}).json()
    assert (repo["environment"], repo["exposure"]) == ("production", None)
    # A change that does not mention them leaves them alone.
    edit = {k: v for k, v in WEB.items() if k != "kind"}
    assert (
        call(world, "PATCH", f"/api/v1/assets/{web['id']}", edit).json()["environment"]
        == "production"
    )
    rows = world.client.get(f"{HUBS}/{world.hub}/assets").json()
    assert {r["name"]: r["environment"] for r in rows} == {
        "Code": "production",
        "Site": "production",
    }
