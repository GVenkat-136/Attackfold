"""The Hub's Asset list and activity log show a person only what they may see."""

# Fixtures imported from another test file look like redefinitions.
# ruff: noqa: F401, F811
from typing import Any

from test_assets import call
from test_hubs_and_scopes import HUBS, SCOPES, World
from test_sweeps import REPO, add_asset, finding, queue, run, sandbox, start, world


def assets(w: World) -> list[dict[str, Any]]:
    return w.client.get(f"{HUBS}/{w.hub}/assets").json()  # type: ignore[no-any-return]


def messages(w: World) -> list[str]:
    return [item["message"] for item in w.client.get(f"{HUBS}/{w.hub}/activity").json()]


def hidden_scope(w: World) -> str:
    """A second Scope that only the Owner belongs to."""
    other = call(w, "POST", f"{HUBS}/{w.hub}/scopes", {"name": "Secret"}).json()["id"]
    call(w, "POST", f"{SCOPES}/{other}/assets", {**REPO, "name": "Hidden"})
    return str(other)


def test_never_scanned_reads_differently_from_clean(
    world: World, sandbox: dict[str, object]
) -> None:
    sandbox["findings"] = [finding(1), finding(2, severity="low", path="b.py")]
    asset = add_asset(world)
    [row] = assets(world)
    assert (row["last_sweep_status"], row["scope_name"]) == (None, "Web App")
    run(world, start(world, asset).json()[0]["id"])
    [row] = assets(world)
    assert row["last_sweep_status"] == "finished"
    assert (row["open_findings"]["high"], row["open_findings"]["low"]) == (1, 1)


def test_others_see_only_their_scopes(world: World) -> None:
    add_asset(world)
    hidden_scope(world)
    assert {a["name"] for a in assets(world)} == {"Code", "Hidden"}
    assert "Added the Asset Hidden" in messages(world)
    for person in ("operator", "auditor"):
        world.act_as(person)
        assert [a["name"] for a in assets(world)] == ["Code"]
        seen = messages(world)
        assert "Added the Asset Code" in seen
        # Nothing about the other Scope, and nothing about the Hub itself.
        assert not any("Hidden" in m or "Secret" in m or "Created the Hub" in m for m in seen)
    world.act_as("outsider")
    assert world.client.get(f"{HUBS}/{world.hub}/assets").status_code == 404
    assert world.client.get(f"{HUBS}/{world.hub}/activity").status_code == 404


def test_activity_names_who_and_what_and_survives_deletion(
    world: World, sandbox: dict[str, object]
) -> None:
    sandbox["findings"] = [finding(1), finding(2, path="b.py")]
    asset = add_asset(world)
    run(world, start(world, asset).json()[0]["id"])
    rows = world.client.get(f"{HUBS}/{world.hub}/findings").json()
    refs = [{"id": r["id"], "revision": r["revision"]} for r in rows]
    call(world, "POST", "/api/v1/findings/status", {"status": "fixed", "findings": refs})
    seen = messages(world)
    assert seen[0] == "Marked 2 findings in Code as Fixed"
    assert {"Ran a Sweep of Code", "Created the Scope Web App"} <= set(seen)
    assert "Added Owner to a Scope" not in seen
    assert call(world, "DELETE", f"/api/v1/assets/{asset}").status_code == 204
    after = world.client.get(f"{HUBS}/{world.hub}/activity").json()
    assert after[0]["message"] == "Deleted the Asset Code"
    assert after[0]["actor"] == "Owner"
    # Nothing links to what is gone.
    assert not any(item["link"] and asset in item["link"] for item in after)


def test_a_new_address_has_not_been_scanned(world: World, sandbox: dict[str, object]) -> None:
    asset = add_asset(world)
    run(world, start(world, asset).json()[0]["id"])
    edit = {**REPO, "target": "https://github.com/acme/other"}
    edit.pop("kind")
    assert call(world, "PATCH", f"/api/v1/assets/{asset}", edit).status_code == 200
    [row] = assets(world)
    assert (row["last_sweep_status"], row["last_sweep_id"]) == (None, None)
