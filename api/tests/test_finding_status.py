"""Marking findings: who may, what happens with two people at once, and when one reopens."""

# Fixtures imported from another test file look like redefinitions.
# ruff: noqa: F401, F811
from typing import Any

import pytest

from test_assets import call
from test_hubs_and_scopes import HUBS, SCOPES, World
from test_sweeps import REPO, add_asset, checked, finding, queue, run, sandbox, start, world

STATUS = "/api/v1/findings/status"


def sweep(w: World, asset: str, *versions: str) -> dict[str, Any]:
    return run(w, start(w, asset, *versions).json()[0]["id"])


def mark(w: World, status: str, *rows: dict[str, Any], reason: str = "Because."):  # type: ignore[no-untyped-def]
    refs = [{"id": row["id"], "revision": row["revision"]} for row in rows]
    return call(w, "POST", STATUS, {"status": status, "reason": reason, "findings": refs})


def listed(w: World, query: str = "") -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = w.client.get(f"{HUBS}/{w.hub}/findings{query}").json()
    return result


@pytest.fixture
def two(world: World, sandbox: dict[str, object]) -> str:
    sandbox["findings"] = [finding(1), finding(2, severity="low", path="b.py")]
    asset = add_asset(world)
    sweep(world, asset)
    return asset


@pytest.mark.parametrize(
    ("person", "change", "read"),
    [
        ("operator", 204, 200),
        ("auditor", 403, 200),
        ("bystander", 403, 403),
        ("outsider", 404, 404),
    ],
)
def test_who_may_change_and_read(
    world: World, two: str, person: str, change: int, read: int
) -> None:
    [row, _] = listed(world)
    world.act_as(person)
    assert mark(world, "fixed", row).status_code == change
    assert world.client.get(f"/api/v1/findings/{row['id']}/events").status_code == read
    world.act_as("owner")
    assert (listed(world, "?status=fixed") != []) == (change == 204)


def test_the_list_says_who_may_change(world: World, two: str) -> None:
    assert {row["can_change"] for row in listed(world)} == {True}
    world.act_as("auditor")
    assert {row["can_change"] for row in listed(world)} == {False}


def test_a_change_is_recorded_with_who_and_why(world: World, two: str) -> None:
    [row, _] = listed(world)
    assert mark(world, "accepted_risk", row, reason=" Internal\x00 only. ").status_code == 204
    [event] = world.client.get(f"/api/v1/findings/{row['id']}/events").json()
    assert (event["by"], event["reason"]) == ("Owner", "Internal only.")
    assert (event["from_status"], event["to_status"]) == ("open", "accepted_risk")


def test_a_reason_is_needed_to_dismiss_or_accept(world: World, two: str) -> None:
    [row, _] = listed(world)
    for status in ("dismissed", "accepted_risk"):
        assert mark(world, status, row, reason="  ").status_code == 422
    assert mark(world, "fixed", row, reason="").status_code == 204


def test_a_stale_change_is_refused_and_nothing_moves(world: World, two: str) -> None:
    [first, second] = listed(world)
    assert mark(world, "fixed", first).status_code == 204
    # "first" is now out of date, so neither of the two changes.
    response = mark(world, "dismissed", first, second)
    assert response.status_code == 409 and "Reload" in response.json()["detail"]
    assert sorted(row["status"] for row in listed(world)) == ["fixed", "open"]


def test_the_list_is_filtered(world: World, two: str) -> None:
    [high, low] = listed(world)
    mark(world, "dismissed", low)
    assert [r["id"] for r in listed(world, "?status=open")] == [high["id"]]
    assert [r["id"] for r in listed(world, "?severity=low")] == [low["id"]]
    assert len(listed(world, "?category=secrets")) == 2
    assert listed(world, "?category=code") == []
    assert len(listed(world, f"?asset_id={two}")) == 2
    assets = world.client.get(f"{HUBS}/{world.hub}/finding-assets").json()
    assert [a["id"] for a in assets] == [two]


def test_dismissed_stays_and_a_fixed_secret_in_history_stays(world: World, two: str) -> None:
    [high, low] = listed(world)
    mark(world, "dismissed", high)
    mark(world, "fixed", low)
    sweep(world, two)
    assert {r["id"]: r["status"] for r in listed(world)} == {
        high["id"]: "dismissed",
        low["id"]: "fixed",
    }


def test_a_fixed_secret_that_still_works_reopens(world: World, sandbox: dict[str, object]) -> None:
    asset = add_asset(world)
    sweep(world, asset)
    [row] = listed(world)
    mark(world, "fixed", row)
    edit = {**REPO, "verify_secrets": True}
    edit.pop("kind")
    call(world, "PATCH", f"/api/v1/assets/{asset}", edit)
    sandbox["checked"] = [checked(1, "confirmed")]
    sweep(world, asset)
    [again] = listed(world)
    assert (again["status"], again["revision"]) == ("open", 2)
    events = world.client.get(f"/api/v1/findings/{row['id']}/events").json()
    assert (events[0]["by"], events[0]["reason"]) == ("Attackfold", "The secret still works.")


def test_a_fixed_dependency_reopens_only_on_the_default_branch(
    world: World, sandbox: dict[str, object]
) -> None:
    sandbox["findings"] = []
    sandbox["dependencies"] = [finding(3, line=0, commit=None)]
    asset = add_asset(world, scan_types=["dependencies"])
    sweep(world, asset)
    [row] = listed(world)
    mark(world, "fixed", row)
    sweep(world, asset, "old-branch")
    assert listed(world)[0]["status"] == "fixed"
    # Asked for before the fix was marked, so it may have read the old code.
    early = start(world, asset).json()[0]["id"]
    mark(world, "open", listed(world)[0])
    mark(world, "fixed", listed(world)[0])
    run(world, early)
    assert listed(world)[0]["status"] == "fixed"
    sweep(world, asset)
    assert listed(world)[0]["status"] == "open"


def test_an_old_address_is_read_only(world: World, sandbox: dict[str, object], two: str) -> None:
    first = world.client.get(f"/api/v1/assets/{two}/sweeps").json()[0]["id"]
    [row, _] = listed(world)
    edit = {**REPO, "target": "https://github.com/acme/other"}
    edit.pop("kind")
    assert call(world, "PATCH", f"/api/v1/assets/{two}", edit).status_code == 200
    seen = world.client.get(f"/api/v1/sweeps/{first}").json()["findings"]
    assert {item["can_change"] for item in seen} == {False}
    assert mark(world, "fixed", row).status_code == 404


def test_the_scope_role_decides_for_every_finding_in_a_bulk_change(world: World, two: str) -> None:
    other = call(world, "POST", f"{HUBS}/{world.hub}/scopes", {"name": "Other"}).json()["id"]
    created = call(world, "POST", f"{SCOPES}/{other}/assets", {**REPO, "name": "Second"})
    sweep(world, str(created.json()["id"]))
    rows = listed(world)
    assert len(rows) == 4
    # An Operator of the Hub who was never added to the other Scope.
    world.act_as("operator")
    visible = listed(world)
    assert len(visible) == 2
    hidden = [r for r in rows if r["id"] not in {v["id"] for v in visible}]
    assert mark(world, "fixed", visible[0], hidden[0]).status_code == 403
    assert {r["status"] for r in listed(world)} == {"open"}
