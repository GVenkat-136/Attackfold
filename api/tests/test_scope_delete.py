"""Deleting a Scope: who may, what goes with it and what is kept."""

from sqlalchemy import select

from shared.db import Asset, AuditLog, Scope, Sweep, SweepStatus, Target
from test_assets import FakeQueue, call, queue, world  # noqa: F401 - the fixtures
from test_hubs_and_scopes import HUBS, SCOPES, World
from test_sweeps import start
from test_targets import REPO, set_up


def test_an_owner_deletes_a_scope_with_everything_in_it(
    world: World,  # noqa: F811
    queue: FakeQueue,  # noqa: F811
) -> None:
    path = f"{SCOPES}/{world.scope}"
    asset = set_up(world, targets=[REPO]).json()
    assert start(world, asset["id"]).status_code == 201
    # Not while a Sweep is running.
    assert call(world, "DELETE", path).status_code == 409
    sweep = world.db.scalars(select(Sweep)).one()
    sweep.status = SweepStatus.FINISHED
    world.db.commit()

    assert call(world, "DELETE", path).status_code == 204
    world.db.expire_all()
    for table in (Scope, Asset, Target, Sweep):
        assert world.db.scalars(select(table)).all() == []
    assert world.client.get(path).status_code == 404
    entry = world.db.scalars(select(AuditLog).where(AuditLog.action == "scope.deleted")).one()
    assert entry.detail is not None and entry.detail["assets"] == "1"
    feed = world.client.get(f"{HUBS}/{world.hub}/activity").json()
    assert feed[0]["message"].startswith("Deleted the Scope ")
    assert all(item["link"] is None for item in feed if "Scope" in item["message"])


def test_only_an_owner_may_delete_a_scope(world: World) -> None:  # noqa: F811
    for person in ("auditor", "operator"):
        world.act_as(person)
        assert call(world, "DELETE", f"{SCOPES}/{world.scope}").status_code == 403
    assert len(world.db.scalars(select(Scope)).all()) == 1
