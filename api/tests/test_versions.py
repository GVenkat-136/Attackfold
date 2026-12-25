"""Choosing branches and tags, and comparing what two Sweeps found."""

# Fixtures imported from another test file look like redefinitions.
# ruff: noqa: F401, F811
import json
import uuid

import pytest
from sqlalchemy import update
from sqlalchemy.orm import Session

from shared.db import Sweep, SweepStatus
from shared.sweeps import valid_version
from test_assets import FakeQueue, call
from test_hubs_and_scopes import World
from test_sweeps import add_asset, finding, queue, run, sandbox, start, world
from workers.sandbox import docker
from workers.tasks import versions as worker


def versions_of(w: World, asset: str) -> dict[str, object]:
    result: dict[str, object] = w.client.get(f"/api/v1/assets/{asset}/versions").json()
    return result


def compare(w: World, asset: str, base: str, head: str):  # type: ignore[no-untyped-def]
    return w.client.get(f"/api/v1/assets/{asset}/comparison?base={base}&head={head}")


@pytest.mark.parametrize("name", ["main", "release/1.2", "v2.0.0", "fix_a+b"])
def test_ordinary_names_are_accepted(name: str) -> None:
    assert valid_version(name)


@pytest.mark.parametrize(
    "name", ["", "-x", "--upload-pack=x", "a..b", "a b", "a:b", "a\nb", "a.lock", "/a", "a@{1}"]
)
def test_dangerous_names_are_refused(name: str) -> None:
    assert not valid_version(name)


def test_branches_and_tags_are_listed_by_a_worker(
    world: World,
    queue: FakeQueue,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asset = add_asset(world)
    asked = call(world, "POST", f"/api/v1/assets/{asset}/versions")
    assert asked.status_code == 202 and asked.json()["is_listing"]
    assert queue.sent[-1] == ("workers.tasks.versions.list_versions", [asset])
    assert call(world, "POST", f"/api/v1/assets/{asset}/versions").status_code == 403

    names = {"branches": ["main", "-bad"], "tags": ["v1", "v2"]}
    monkeypatch.setattr(docker, "repository_versions", lambda *_: json.dumps(names).encode())
    with Session(world.db.get_bind()) as worker_db:
        worker.execute(worker_db, uuid.UUID(asset))
    world.db.expire_all()
    listed = versions_of(world, asset)
    assert (listed["branches"], listed["tags"], listed["is_listing"]) == (
        ["main"],
        ["v2", "v1"],
        False,
    )


def test_an_auditor_reads_versions_but_cannot_load_them(world: World) -> None:
    asset = add_asset(world)
    world.act_as("auditor")
    assert world.client.get(f"/api/v1/assets/{asset}/versions").status_code == 200
    assert call(world, "POST", f"/api/v1/assets/{asset}/versions").status_code == 403


def test_each_chosen_version_gets_its_own_sweep(
    world: World,
    sandbox: dict[str, object],
) -> None:
    asset = add_asset(world)
    created = start(world, asset, "main", "v1", "main")
    assert [item["version"] for item in created.json()] == ["main", "v1"]
    run(world, created.json()[1]["id"])
    assert sandbox["version"] == "v1"
    assert start(world, asset, "--upload-pack=x").status_code == 409


def test_comparison_shows_new_fixed_and_unchanged(
    world: World,
    sandbox: dict[str, object],
) -> None:
    asset = add_asset(world)
    sandbox["findings"] = [finding(1), finding(2)]
    base = start(world, asset, "v1").json()[0]["id"]
    run(world, base)
    sandbox["findings"] = [finding(2), finding(3)]
    head = start(world, asset, "v2").json()[0]["id"]
    run(world, head)
    result = compare(world, asset, base, head).json()
    lines = {
        group: [item["line"] for item in result[group]]
        for group in ("new", "fixed", "unchanged", "not_compared")
    }
    assert lines == {"new": [3], "fixed": [1], "unchanged": [2], "not_compared": []}


def test_nothing_is_called_fixed_when_the_scanner_failed(
    world: World,
    sandbox: dict[str, object],
) -> None:
    asset = add_asset(world)
    base = start(world, asset, "v1").json()[0]["id"]
    run(world, base)
    sandbox["error"] = "The scanner failed."
    head = start(world, asset, "v2").json()[0]["id"]
    run(world, head)
    assert compare(world, asset, base, head).status_code == 409
    # Even a Sweep that finished overall says nothing about a scanner that did not.
    world.db.execute(update(Sweep).values(status=SweepStatus.FINISHED))
    world.db.commit()
    result = compare(world, asset, base, head).json()
    assert result["fixed"] == [] and len(result["not_compared"]) == 1


def test_comparison_stays_inside_the_asset_and_its_permissions(
    world: World,
    sandbox: dict[str, object],
) -> None:
    asset, other = add_asset(world), add_asset(world, name="Other")
    base = start(world, asset).json()[0]["id"]
    run(world, base)
    head = start(world, other).json()[0]["id"]
    run(world, head)
    assert compare(world, asset, base, head).status_code == 404
    world.act_as("bystander")
    assert compare(world, asset, base, base).status_code == 403
    world.act_as("outsider")
    assert compare(world, asset, base, base).status_code == 404
