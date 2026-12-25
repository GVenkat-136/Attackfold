"""Assets by category, with several targets and components."""

import uuid

from sqlalchemy import func, select

from shared.db import AuditLog, Component, Plan, Sweep
from test_assets import FakeQueue, call, queue, world  # noqa: F401 - the fixtures
from test_hubs_and_scopes import SCOPES, World
from test_sweeps import start

REPO = {
    "type": "repository",
    "address": "https://github.com/acme/shop",
    "scan_types": ["secrets"],
}
SITE = {
    "type": "web",
    "address": "https://shop.example.com",
    "scan_types": ["dynamic"],
    "environment": "production",
    "exposure": "internet",
    "component": "Storefront",
}


def set_up(w: World, **changes: object):  # type: ignore[no-untyped-def]
    body = {"category": "web_application", "name": "Shop", "targets": [SITE, REPO], **changes}
    return call(w, "POST", f"{SCOPES}/{w.scope}/assets/setup", body)


def test_one_asset_holds_several_targets_and_nothing_is_started(
    world: World,  # noqa: F811
    queue: FakeQueue,  # noqa: F811
) -> None:
    created = set_up(world)
    assert created.status_code == 201
    asset = created.json()
    assert (asset["category"], asset["kind"], asset["target_count"]) == (
        "web_application",
        "web_app",
        2,
    )
    by_type = {target["type"]: target for target in asset["targets"]}
    assert by_type["web"]["component"] == "Storefront"
    assert by_type["web"]["proof"]["status"] == "unverified"
    assert by_type["repository"]["proof"] is None
    # The older single fields describe the first target.
    assert asset["target"] == SITE["address"]
    assert queue.sent == []
    assert world.db.scalar(select(func.count(Sweep.id))) == 0


def test_an_asset_can_start_empty_and_get_a_target_later(world: World) -> None:  # noqa: F811
    asset = set_up(world, targets=[]).json()
    assert (asset["target"], asset["target_count"], asset["scan_types"]) == ("", 0, [])
    assert start(world, asset["id"]).status_code == 409
    added = call(world, "POST", f"/api/v1/assets/{asset['id']}/targets", REPO)
    assert added.status_code == 201
    assert added.json()["kind"] == "web_app"
    assert start(world, asset["id"]).status_code == 201


def test_a_repository_is_scanned_inside_a_web_application(world: World) -> None:  # noqa: F811
    asset = set_up(world).json()
    repository = next(t for t in asset["targets"] if t["type"] == "repository")
    sweeps = start(world, asset["id"]).json()
    assert [(s["target_id"], s["target"]) for s in sweeps] == [(repository["id"], REPO["address"])]
    listed = call(world, "GET", f"/api/v1/assets/{asset['id']}/sweeps?target_id={repository['id']}")
    assert len(listed.json()) == 1
    refused = call(world, "DELETE", f"/api/v1/targets/{repository['id']}")
    assert refused.status_code == 409 and "has Sweeps" in refused.json()["detail"]


def test_targets_are_checked_and_limited(world: World) -> None:  # noqa: F811
    asset = set_up(world, targets=[SITE]).json()
    url = f"/api/v1/assets/{asset['id']}/targets"
    assert call(world, "POST", url, SITE).status_code == 409
    wrong = {"type": "cloud_account", "address": "123456789012", "platform": "aws",
             "scan_types": ["infrastructure"]}  # fmt: skip
    assert call(world, "POST", url, wrong).status_code == 400
    assert call(world, "POST", url, {**SITE, "address": "https://127.0.0.1"}).status_code == 400
    for number in range(4):
        body = {**REPO, "address": f"https://github.com/acme/r{number}"}
        assert call(world, "POST", url, body).status_code == 201
    over = call(world, "POST", url, {**REPO, "address": "https://github.com/acme/r9"})
    assert over.status_code == 403 and "5 targets" in over.json()["detail"]
    # The limit is the plan's, so changing the plan changes it.
    for plan in world.db.scalars(select(Plan)):
        plan.limits = {**plan.limits, "targets_per_asset": 6}
    world.db.commit()
    again = call(world, "POST", url, {**REPO, "address": "https://github.com/acme/r9"})
    assert again.status_code == 201


def test_changing_and_removing_a_target(world: World) -> None:  # noqa: F811
    asset = set_up(world, targets=[SITE]).json()
    [site] = asset["targets"]
    moved = {**SITE, "address": "https://new.example.com", "component": "Admin"}
    del moved["type"]
    changed = call(world, "PATCH", f"/api/v1/targets/{site['id']}", moved).json()
    [target] = changed["targets"]
    assert target["proof"]["value"] != site["proof"]["value"]
    assert [c.name for c in world.db.scalars(select(Component))] == ["Admin"]
    removed = call(world, "DELETE", f"/api/v1/targets/{site['id']}")
    assert removed.status_code == 200 and removed.json()["target_count"] == 0
    assert world.db.scalar(select(func.count(Component.id))) == 0


def test_the_category_can_change_only_if_it_fits_the_targets(world: World) -> None:  # noqa: F811
    asset = set_up(world).json()
    url = f"/api/v1/assets/{asset['id']}/profile"
    profile = {"name": "Shop", "description": "Our store", "category": "code_project"}
    assert call(world, "PATCH", url, profile).status_code == 409
    changed = call(world, "PATCH", url, {**profile, "category": "web_application"}).json()
    assert changed["description"] == "Our store"


def test_auditors_and_outsiders_cannot_change_targets(world: World) -> None:  # noqa: F811
    asset = set_up(world).json()
    target = asset["targets"][0]["id"]
    world.act_as("auditor")
    assert call(world, "DELETE", f"/api/v1/targets/{target}").status_code == 403
    add = call(world, "POST", f"/api/v1/assets/{asset['id']}/targets", REPO)
    assert add.status_code == 403
    assert call(world, "DELETE", f"/api/v1/targets/{uuid.uuid4()}").status_code == 404


def test_the_older_edit_cannot_make_a_duplicate_and_setup_is_audited(
    world: World,  # noqa: F811
) -> None:
    second = {**SITE, "address": "https://other.example.com"}
    asset = set_up(world, targets=[SITE, second]).json()
    edit = {"name": "Shop", "target": second["address"], "scan_types": ["dynamic"]}
    assert call(world, "PATCH", f"/api/v1/assets/{asset['id']}", edit).status_code == 409
    actions = world.db.scalars(select(AuditLog.action)).all()
    assert actions.count("asset.target_added") == 2
    hex_ip = {**SITE, "address": "https://0x7f.0x0.0x0.0x1"}
    url = f"/api/v1/assets/{asset['id']}/targets"
    assert call(world, "POST", url, hex_ip).status_code == 400


def test_source_code_has_an_environment_but_no_exposure(world: World) -> None:  # noqa: F811
    repository = {**REPO, "environment": "staging", "exposure": "internet"}
    [target] = set_up(world, targets=[repository]).json()["targets"]
    assert (target["environment"], target["exposure"]) == ("staging", None)
    changes = {**repository, "environment": "production"}
    del changes["type"]
    changed = call(world, "PATCH", f"/api/v1/targets/{target['id']}", changes).json()
    assert changed["environment"] == "production"
