"""Assets: permissions, input rules, limits and ownership checks."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.queue import get_queue
from app.core.settings import ApiSettings
from app.main import app
from app.schemas.assets import AssetUpdate
from app.services.assets import update_asset
from shared.db import Asset, AuditLog, Hub, Target, VerificationMethod, VerificationStatus
from test_hubs_and_scopes import HUBS, SCOPES, World
from workers.tasks import verification

ASSETS = "/api/v1/assets"
WEB = {
    "name": "Site",
    "kind": "web_app",
    "target": "https://shop.example.com/app/",
    "scan_types": ["dynamic"],
}


class FakeQueue:
    def __init__(self) -> None:
        self.sent: list[tuple[str, list[str]]] = []
        self.broken = False

    def send(self, task: str, args: list[str]) -> None:
        if self.broken:
            raise ConnectionError("no broker")
        self.sent.append((task, args))


@pytest.fixture
def queue() -> Iterator[FakeQueue]:
    fake = FakeQueue()
    app.dependency_overrides[get_queue] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_queue, None)


@pytest.fixture
def world(client: TestClient, db: Session, settings: ApiSettings, queue: FakeQueue) -> World:
    return World(client, db, settings)


def call(w: World, method: str, path: str, body: object = None):  # type: ignore[no-untyped-def]
    return w.client.request(method, path, json=body, headers={"origin": "http://localhost:4700"})


def add(w: World, **changes: object):  # type: ignore[no-untyped-def]
    return call(w, "POST", f"{SCOPES}/{w.scope}/assets", {**WEB, **changes})


# list, create, read, update, verify, delete
EXPECTED = {
    "owner": [200, 201, 200, 200, 202, 204],
    "operator": [200, 201, 200, 200, 202, 204],
    "auditor": [200, 403, 200, 403, 403, 403],
    "bystander": [403, 403, 403, 403, 403, 403],
    "outsider": [404, 404, 404, 404, 404, 404],
}


@pytest.mark.parametrize("person", EXPECTED)
def test_permissions_on_every_route(world: World, person: str) -> None:
    asset = add(world).json()["id"]
    world.act_as(person)
    changed = {key: value for key, value in WEB.items() if key != "kind"}
    actual = [
        call(world, "GET", f"{SCOPES}/{world.scope}/assets").status_code,
        add(world, name="Second").status_code,
        call(world, "GET", f"{ASSETS}/{asset}").status_code,
        call(world, "PATCH", f"{ASSETS}/{asset}", changed).status_code,
        call(world, "POST", f"{ASSETS}/{asset}/verification", {"method": "dns"}).status_code,
        call(world, "DELETE", f"{ASSETS}/{asset}").status_code,
    ]
    assert actual == EXPECTED[person]


def test_an_address_is_tidied_and_starts_unproven(world: World) -> None:
    created = add(world, target="https://Shop.Example.com:443/app/").json()
    assert created["target"] == "https://shop.example.com/app"
    assert created["verification_status"] == "unverified"
    assert created["proof"]["dns_record_name"] == "_attackfold.shop.example.com"
    assert created["proof"]["file_url"].startswith("https://shop.example.com/.well-known/")
    assert created["proof"]["value"].startswith("attackfold-verification=")


@pytest.mark.parametrize(
    "target",
    [
        "http://example.com",
        "https://localhost",
        "https://127.0.0.1",
        "https://[::1]/",
        "https://169.254.169.254/latest",
        "https://2130706433",
        "https://127.1",
        "https://printer.local",
        "https://db.internal",
        "https://user:secret@example.com",
        "https://example.com/?token=abc",
        "https://example.com/#x",
        "https://example.com\\@evil.example",
        "https://exa mple.com",
        "https://example.com:99999",
        "javascript:alert(1)",
    ],
)
def test_unsafe_addresses_are_refused(world: World, target: str) -> None:
    assert add(world, target=target).status_code == 400


@pytest.mark.parametrize(
    ("kind", "target", "platform", "scans", "status"),
    [
        ("mobile_app", "com.example.shop", "android", ["mobile_analysis"], 201),
        ("mobile_app", "com.example.shop", None, ["mobile_analysis"], 400),
        ("cloud_account", "123456789012", "aws", ["infrastructure"], 201),
        ("cloud_account", "AKIAIOSFODNN7EXAMPLE", "aws", ["infrastructure"], 400),
        ("repository", "https://github.com/acme/shop", None, ["secrets", "code"], 201),
        ("repository", "https://github.com/acme/shop", None, ["dynamic"], 400),
        ("repository", "https://github.com/acme/shop", None, [], 400),
    ],
)
def test_each_kind_has_its_own_rules(
    world: World, kind: str, target: str, platform: str | None, scans: list[str], status: int
) -> None:
    response = add(world, kind=kind, target=target, platform=platform, scan_types=scans)
    assert response.status_code == status
    if status == 201 and kind != "ai_model":
        assert response.json()["proof"] is None


def test_free_hubs_stop_at_three_assets(world: World) -> None:
    world.db.execute(update(Hub).values(trial_ends_at=datetime.now(UTC) - timedelta(days=1)))
    world.db.commit()
    codes = [add(world, name=f"Site {number}").status_code for number in range(4)]
    assert codes == [201, 201, 201, 403]
    message = add(world, name="More").json()["detail"]
    assert message == "Your Free plan allows 3 Assets in a Hub. Pro allows 20."


def test_the_limit_counts_the_whole_hub(world: World) -> None:
    world.db.execute(update(Hub).values(trial_ends_at=datetime.now(UTC) - timedelta(days=1)))
    world.db.commit()
    for number in range(3):
        add(world, name=f"Site {number}")
    other = call(world, "POST", f"{HUBS}/{world.hub}/scopes", {"name": "API"}).json()["id"]
    assert call(world, "POST", f"{SCOPES}/{other}/assets", WEB).status_code == 403


def test_checks_are_queued_and_spaced_out(world: World, queue: FakeQueue) -> None:
    asset = add(world).json()["id"]
    path = f"{ASSETS}/{asset}/verification"
    started = call(world, "POST", path, {"method": "file"})
    assert started.json()["proof"]["status"] == "checking"
    assert queue.sent[0][1][2:4] == ["file", "https://shop.example.com/app"]
    assert call(world, "POST", path, {"method": "file"}).status_code == 429
    world.db.execute(
        update(Target).values(
            check_requested_at=datetime.now(UTC) - timedelta(minutes=1), checks_in_window=20
        )
    )
    world.db.commit()
    assert call(world, "POST", path, {"method": "file"}).status_code == 429


def test_a_broken_queue_is_reported(world: World, queue: FakeQueue) -> None:
    asset = add(world).json()["id"]
    queue.broken = True
    response = call(world, "POST", f"{ASSETS}/{asset}/verification", {"method": "dns"})
    assert response.status_code == 503
    assert call(world, "GET", f"{ASSETS}/{asset}").json()["proof"]["status"] == "failed"


def start_check(world: World, asset: str) -> datetime:
    """Asks for a check through the API, past the wait between checks."""
    world.db.execute(update(Target).values(check_requested_at=None))
    world.db.commit()
    assert call(world, "POST", f"{ASSETS}/{asset}/verification", {"method": "dns"}).is_success
    world.db.expire_all()
    requested = world.db.get_one(Target, uuid.UUID(asset)).check_requested_at
    assert requested is not None
    return requested


def run_check(world: World, asset: str, target: str, requested: datetime) -> Target:
    with Session(world.db.get_bind()) as worker_db:
        verification.run_verification(
            worker_db,
            uuid.UUID(asset),
            world.id("owner"),
            VerificationMethod.DNS,
            target,
            requested,
        )
    world.db.expire_all()
    return world.db.get_one(Target, uuid.UUID(asset))


def test_the_worker_records_the_result_and_a_new_target_needs_new_proof(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    created = add(world).json()
    asset, target = created["id"], created["target"]
    monkeypatch.setattr(verification, "check_ownership", lambda *args: "Not found.")
    assert run_check(world, asset, target, start_check(world, asset)).verification_status is (
        VerificationStatus.FAILED
    )
    monkeypatch.setattr(verification, "check_ownership", lambda *args: None)
    assert run_check(world, asset, target, start_check(world, asset)).verification_status is (
        VerificationStatus.VERIFIED
    )
    assert "asset.verified" in set(world.db.scalars(select(AuditLog.action)))

    moved = {"name": "Site", "target": "https://other.example.com", "scan_types": ["dynamic"]}
    changed = call(world, "PATCH", f"{ASSETS}/{asset}", moved).json()
    assert changed["verification_status"] == "unverified"
    assert changed["proof"]["value"] != created["proof"]["value"]
    # A result that arrives late for the old target changes nothing.
    late = run_check(world, asset, target, datetime.now(UTC))
    assert late.verification_status is VerificationStatus.UNVERIFIED


def test_an_older_check_cannot_overwrite_a_newer_one(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    created = add(world).json()
    asset, target = created["id"], created["target"]
    older = start_check(world, asset)
    newer = start_check(world, asset)
    monkeypatch.setattr(verification, "check_ownership", lambda *args: "Not found.")
    run_check(world, asset, target, newer)
    monkeypatch.setattr(verification, "check_ownership", lambda *args: None)
    assert run_check(world, asset, target, older).verification_status is VerificationStatus.FAILED


def test_an_edit_reads_the_latest_row_so_no_proof_moves_to_a_new_target(world: World) -> None:
    asset_id = add(world).json()["id"]
    stale = world.db.get_one(Asset, uuid.UUID(asset_id))
    assert stale.primary is not None
    assert stale.primary.verification_status is VerificationStatus.UNVERIFIED
    # A check succeeds after the edit has already loaded the Asset.
    with Session(world.db.get_bind()) as other:
        other.execute(
            update(Target).values(
                verification_status=VerificationStatus.VERIFIED,
                verified_target=stale.primary.address,
            )
        )
        other.commit()
    body = AssetUpdate(name="Site", target="https://victim.example.com", scan_types=["dynamic"])
    update_asset(world.db, world.id("owner"), stale, body)
    world.db.expire_all()
    saved = world.db.get_one(Target, uuid.UUID(asset_id))
    assert saved.proof_state(datetime.now(UTC)) is VerificationStatus.UNVERIFIED
    assert saved.verification_status is VerificationStatus.UNVERIFIED


def test_proof_counts_only_for_the_target_that_was_proven(world: World) -> None:
    add(world)
    world.db.execute(
        update(Target).values(
            verification_status=VerificationStatus.VERIFIED,
            verified_target="https://elsewhere.example.com",
        )
    )
    world.db.commit()
    listed = call(world, "GET", f"{SCOPES}/{world.scope}/assets").json()
    assert listed[0]["verification_status"] == "unverified"


def test_a_check_that_never_answers_ends_as_failed(world: World) -> None:
    asset = add(world).json()["id"]
    start_check(world, asset)
    world.db.execute(
        update(Target).values(check_requested_at=datetime.now(UTC) - timedelta(hours=1))
    )
    world.db.commit()
    proof = call(world, "GET", f"{ASSETS}/{asset}").json()["proof"]
    assert (proof["status"], proof["message"]) == ("failed", "The check did not finish. Try again.")


def test_deleting_and_adding_again_does_not_reset_the_limit(world: World) -> None:
    codes = []
    for _ in range(51):
        asset = add(world).json()["id"]
        path = f"{ASSETS}/{asset}/verification"
        codes.append(call(world, "POST", path, {"method": "dns"}).status_code)
        call(world, "DELETE", f"{ASSETS}/{asset}")
    assert codes == [202] * 50 + [429]
