"""Choosing a branch for source code, before and after the Asset exists."""

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from shared.db import BranchLookup, Sweep
from test_assets import FakeQueue, call, queue, world  # noqa: F401 - the fixtures
from test_hubs_and_scopes import SCOPES, World
from test_sweeps import start
from test_targets import REPO, set_up
from workers.sandbox import docker
from workers.tasks import versions

URL = REPO["address"]


def test_branches_are_read_before_the_asset_exists(
    world: World,  # noqa: F811
    queue: FakeQueue,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = f"{SCOPES}/{world.scope}/branches"
    assert call(world, "GET", f"{path}?url={URL}").json()["listed"] is False
    assert call(world, "POST", path, {"url": URL}).json()["is_listing"] is True
    assert call(world, "POST", path, {"url": URL}).status_code == 403
    [(task, [lookup_id])] = queue.sent
    assert task == "workers.tasks.versions.look_up_branches"
    output = '{"branches": ["main", "develop", "bad..name"], "tags": []}'
    monkeypatch.setattr(docker, "repository_versions", lambda *args: output)
    with Session(world.db.get_bind()) as worker_db:
        versions.execute_lookup(worker_db, uuid.UUID(lookup_id))
    listed = call(world, "GET", f"{path}?url={URL}").json()
    assert (listed["branches"], listed["is_listing"]) == (["develop", "main"], False)


def test_only_public_repository_hosts_and_managers(world: World) -> None:  # noqa: F811
    path = f"{SCOPES}/{world.scope}/branches"
    assert call(world, "POST", path, {"url": "https://127.0.0.1/a/b"}).status_code == 400
    assert call(world, "POST", path, {"url": "https://example.com/a/b"}).status_code == 409
    world.act_as("auditor")
    assert call(world, "POST", path, {"url": URL}).status_code == 403
    assert call(world, "GET", f"{path}?url={URL}").status_code == 403
    assert world.db.scalars(select(BranchLookup)).all() == []


def test_a_sweep_uses_the_targets_branch_and_each_branch_can_be_a_target(
    world: World,  # noqa: F811
) -> None:
    develop = {**REPO, "branch": "develop", "environment": "staging"}
    main = {**REPO, "branch": "main", "environment": "production"}
    created = set_up(world, targets=[develop, main])
    assert created.status_code == 201
    asset = created.json()
    assert {t["branch"] for t in asset["targets"]} == {"develop", "main"}
    url = f"/api/v1/assets/{asset['id']}/targets"
    assert call(world, "POST", url, main).status_code == 409
    assert call(world, "POST", url, {**REPO, "branch": "-x"}).status_code == 400
    assert start(world, asset["id"]).status_code == 201
    [sweep] = world.db.scalars(select(Sweep)).all()
    assert sweep.version == "develop"


def test_a_hub_gets_few_lookups_at_once_and_one_per_repository(
    world: World,  # noqa: F811
    queue: FakeQueue,  # noqa: F811
) -> None:
    path = f"{SCOPES}/{world.scope}/branches"
    assert call(world, "POST", path, {"url": URL}).status_code == 202
    # The same repository written another way is the same lookup.
    assert call(world, "POST", path, {"url": f"{URL}.git"}).status_code == 403
    assert call(world, "POST", path, {"url": f"{URL}-two"}).status_code == 202
    third = call(world, "POST", path, {"url": f"{URL}-three"})
    assert third.status_code == 403 and "still loading" in third.json()["detail"]
    assert len(queue.sent) == 2


def test_a_failed_read_keeps_no_names(
    world: World,  # noqa: F811
    queue: FakeQueue,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    call(world, "POST", f"{SCOPES}/{world.scope}/branches", {"url": URL})
    lookup = world.db.scalars(select(BranchLookup)).one()
    lookup.branches = ["secret-plans"]
    world.db.commit()

    def refuse(*args: object) -> str:
        raise docker.SandboxError("We could not reach the repository.")

    monkeypatch.setattr(docker, "repository_versions", refuse)
    with Session(world.db.get_bind()) as worker_db:
        versions.execute_lookup(worker_db, lookup.id)
    world.db.refresh(lookup)
    assert (lookup.branches, lookup.error) == ([], "We could not reach the repository.")
