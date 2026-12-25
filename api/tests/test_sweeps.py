"""Sweeps: who may start and read them, limits, and how results are saved."""

import json
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.queue import get_queue, route
from app.core.settings import ApiSettings
from app.main import app
from shared.db import Finding, Hub, Sweep, SweepStatus
from test_assets import FakeQueue, call
from test_hubs_and_scopes import HUBS, SCOPES, World
from workers.sandbox import docker
from workers.tasks import sweeps as worker

REPO = {
    "name": "Code",
    "kind": "repository",
    "target": "https://github.com/acme/shop",
    "scan_types": ["secrets"],
}


@pytest.fixture
def queue() -> Iterator[FakeQueue]:
    fake = FakeQueue()
    app.dependency_overrides[get_queue] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_queue, None)


@pytest.fixture
def world(client: TestClient, db: Session, settings: ApiSettings, queue: FakeQueue) -> World:
    return World(client, db, settings)


def add_asset(w: World, **changes: object) -> str:
    created = call(w, "POST", f"{SCOPES}/{w.scope}/assets", {**REPO, **changes})
    return str(created.json()["id"])


def start(w: World, asset: str, *versions: str):  # type: ignore[no-untyped-def]
    body = {"versions": list(versions)} if versions else None
    return call(w, "POST", f"/api/v1/assets/{asset}/sweeps", body)


def finding(number: int = 1, **changes: object) -> dict[str, object]:
    return {
        "rule_id": "github-pat",
        "title": "GitHub token",
        "severity": "high",
        "path": "app.py",
        "line": number,
        "commit": "abc",
        "evidence": "token = ••••••",
        "explanation": "A token is stored in the repository.",
        "guidance": "Replace it.",
        "proof_status": "unconfirmed",
        "proof_reason": "Not checked.",
        "fingerprint": f"{number:064d}",
        **changes,
    }


@pytest.fixture
def sandbox(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """Stands in for Docker. Set "findings" or "error" to choose what happens."""
    state: dict[str, object] = {"findings": [finding(1)], "error": None, "scans": 0}

    @contextmanager
    def fetched(
        run_id: str, url: str, version: str | None = None, token: str | None = None
    ) -> Iterator[docker.Source]:
        state["url"], state["version"], state["token"] = url, version, token
        yield docker.Source("volume", "a" * 40)

    def scan(
        run_id: str,
        image: str,
        source: docker.Source,
        database: str | None = None,
        verify_hosts: list[str] | None = None,
    ) -> bytes:
        if "trufflehog" in image:
            state["verify_hosts"] = verify_hosts
            if state["error"]:
                raise docker.SandboxError(str(state["error"]))
            output = {
                "engine": "trufflehog",
                "engine_version": "3.101.0",
                "findings": state.get("checked", []),
            }
            return json.dumps({"output": output, "raw": []}).encode()
        if "opengrep" in image:
            if state["error"]:
                raise docker.SandboxError(str(state["error"]))
            output = {"engine": "opengrep", "engine_version": "2.2.0", "findings": []}
            return json.dumps({"output": output, "raw": []}).encode()
        state["scans"] = int(str(state["scans"])) + 1
        if database:
            output = {
                "engine": "trivy",
                "engine_version": "0.77.0",
                "findings": state.get("dependencies", []),
                "sbom": {"bomFormat": "CycloneDX"},
            }
            return json.dumps({"output": output, "raw": []}).encode()
        if state["error"]:
            raise docker.SandboxError(str(state["error"]))
        output = {"engine": "gitleaks", "engine_version": "8.30.1", "findings": state["findings"]}
        return json.dumps(
            {
                "output": output,
                "raw": [{"rule": "github-pat", "path": "app.py", "line": 1, "commit": "abc"}],
            }
        ).encode()

    monkeypatch.setattr(docker, "remove_left_overs", lambda: None)
    monkeypatch.setattr(docker, "fetched_repository", fetched)
    monkeypatch.setattr(docker, "run_scanner", scan)
    monkeypatch.setattr(docker, "update_database", lambda *_: None)
    return state


def run(w: World, sweep_id: str) -> dict[str, object]:
    with Session(w.db.get_bind(), expire_on_commit=False) as worker_db:
        worker.execute(worker_db, uuid.UUID(sweep_id))
    w.db.expire_all()
    result: dict[str, object] = w.client.get(f"/api/v1/sweeps/{sweep_id}").json()
    return result


# start, list for the Asset, read, Hub sweeps, Hub findings
EXPECTED = {
    "owner": [201, 200, 200, 200, 200],
    "operator": [201, 200, 200, 200, 200],
    "auditor": [403, 200, 200, 200, 200],
    "bystander": [403, 403, 403, 200, 200],
    "outsider": [404, 404, 404, 404, 404],
}


@pytest.mark.parametrize("person", EXPECTED)
def test_permissions_on_every_route(world: World, sandbox: dict[str, object], person: str) -> None:
    asset = add_asset(world)
    sweep = start(world, asset).json()[0]["id"]
    run(world, sweep)
    world.act_as(person)
    responses = [
        start(world, asset),
        world.client.get(f"/api/v1/assets/{asset}/sweeps"),
        world.client.get(f"/api/v1/sweeps/{sweep}"),
        world.client.get(f"{HUBS}/{world.hub}/sweeps"),
        world.client.get(f"{HUBS}/{world.hub}/findings"),
    ]
    assert [response.status_code for response in responses] == EXPECTED[person]
    if person == "bystander":
        # In the Hub but not the Scope: the Hub lists show them nothing.
        assert responses[3].json() == [] and responses[4].json() == []


def test_a_sweep_row_counts_by_severity_and_names_who_asked(
    world: World, queue: FakeQueue, sandbox: dict[str, object]
) -> None:
    sandbox["findings"] = [finding(1), finding(2), finding(3, severity="critical")]
    asset = add_asset(world)
    run(world, start(world, asset).json()[0]["id"])
    [row] = world.client.get(f"/api/v1/assets/{asset}/sweeps").json()
    assert row["severities"] == {"critical": 1, "high": 2, "medium": 0, "low": 0, "info": 0}
    assert (row["finding_count"], row["requested_by"]) == (3, "Owner")


def test_a_sweep_is_queued_then_saves_its_findings(
    world: World, queue: FakeQueue, sandbox: dict[str, object]
) -> None:
    created = start(world, add_asset(world)).json()[0]
    assert created["status"] == "queued"
    assert queue.sent[-1] == ("workers.tasks.sweeps.run_sweep", [created["id"]])
    done = run(world, created["id"])
    assert (done["status"], done["finding_count"], done["commit"]) == ("finished", 1, "a" * 40)
    assert sandbox["url"] == "https://github.com/acme/shop.git"
    assert done["findings"][0]["proof_status"] == "unconfirmed"  # type: ignore[index]
    # Delivered twice, it runs once.
    run(world, created["id"])
    assert sandbox["scans"] == 1


def test_the_same_issue_stays_one_finding_and_keeps_its_status(
    world: World, sandbox: dict[str, object]
) -> None:
    asset = add_asset(world)
    run(world, start(world, asset).json()[0]["id"])
    world.db.execute(update(Finding).values(status="dismissed"))
    world.db.commit()
    sandbox["findings"] = [finding(1), finding(1), finding(2)]
    second = run(world, start(world, asset).json()[0]["id"])
    assert second["finding_count"] == 2
    assert world.db.scalar(select(func.count(Finding.id))) == 2
    assert set(world.db.scalars(select(Finding.status))) == {"dismissed", "open"}


def test_a_failed_scanner_is_retried_once_and_reported(
    world: World, sandbox: dict[str, object]
) -> None:
    sandbox["error"] = "The scanner failed."
    done = run(world, start(world, add_asset(world)).json()[0]["id"])
    assert (done["status"], done["message"]) == ("failed", "Secrets: The scanner failed.")
    assert sandbox["scans"] == 2


def test_results_that_do_not_fit_the_format_are_refused(
    world: World, sandbox: dict[str, object]
) -> None:
    sandbox["findings"] = [finding(1, severity="urgent")]
    sandbox["checked"] = sandbox["findings"]
    done = run(world, start(world, add_asset(world)).json()[0]["id"])
    assert done["status"] == "failed" and done["findings"] == []


@pytest.mark.parametrize(
    "changes",
    [
        {"target": "https://git.example.com/a/b"},
        {"target": "https://github.com.evil.example/a/b"},
        {"target": "https://github.com:8443/a/b"},
        {"target": "https://github.com/only-owner"},
        {"kind": "web_app", "target": "https://github.com/a/b", "scan_types": ["dynamic"]},
    ],
)
def test_only_known_public_repositories_are_scanned(
    world: World, changes: dict[str, object]
) -> None:
    assert start(world, add_asset(world, **changes)).status_code == 409


def test_sweeps_at_once_and_per_day_are_limited(world: World) -> None:
    world.db.execute(update(Hub).values(trial_ends_at=datetime.now(UTC) - timedelta(days=1)))
    world.db.commit()
    asset = add_asset(world)
    assert start(world, asset).status_code == 201
    waiting = start(world, asset)
    assert waiting.status_code == 403 and "1 Sweeps at a time" in waiting.json()["detail"]
    codes = []
    for _ in range(5):
        world.db.execute(update(Sweep).values(status=SweepStatus.FINISHED))
        world.db.commit()
        codes.append(start(world, asset).status_code)
    assert codes == [201, 201, 201, 201, 403]


def test_a_sweep_that_never_ends_is_shown_as_failed(world: World) -> None:
    sweep = start(world, add_asset(world)).json()[0]["id"]
    world.db.execute(update(Sweep).values(created_at=datetime.now(UTC) - timedelta(hours=2)))
    world.db.commit()
    shown = world.client.get(f"/api/v1/sweeps/{sweep}").json()
    assert shown["status"] == "failed" and shown["message"]


def test_a_person_owns_at_most_three_hubs(world: World) -> None:
    codes = [world.send("post", HUBS, name=f"Extra {n}").status_code for n in range(3)]
    assert codes == [201, 201, 403]


def test_an_asset_can_be_deleted_only_after_its_sweep_ends(
    world: World, sandbox: dict[str, object]
) -> None:
    asset = add_asset(world)
    sweep = start(world, asset).json()[0]["id"]
    # Deleting would free a place under the limit while the scan still ran.
    assert call(world, "DELETE", f"/api/v1/assets/{asset}").status_code == 409
    run(world, sweep)
    assert call(world, "DELETE", f"/api/v1/assets/{asset}").status_code == 204
    assert world.db.scalar(select(func.count(Finding.id))) == 0


def test_a_long_wait_does_not_count_against_a_running_sweep(world: World) -> None:
    sweep = start(world, add_asset(world)).json()[0]["id"]
    now = datetime.now(UTC)
    world.db.execute(
        update(Sweep).values(
            status=SweepStatus.RUNNING, created_at=now - timedelta(hours=2), started_at=now
        )
    )
    world.db.commit()
    assert world.client.get(f"/api/v1/sweeps/{sweep}").json()["status"] == "running"


def test_sweeps_wait_in_their_own_queue() -> None:
    assert route("workers.tasks.sweeps.run_sweep") == {"queue": "heavy", "expires": 3600}
    assert route("workers.tasks.verification.verify_asset")["queue"] == "fast"


def test_every_selected_scan_runs_and_dependencies_bring_an_sbom(
    world: World, sandbox: dict[str, object]
) -> None:
    sandbox["dependencies"] = [finding(9, cve="CVE-2021-23337", cvss=7.2, line=0, commit=None)]
    asset = add_asset(world, scan_types=["secrets", "dependencies", "code"])
    done = run(world, start(world, asset).json()[0]["id"])
    engines = [s["engine"] for s in done["scanners"]]  # type: ignore[attr-defined]
    assert engines == ["opengrep", "trivy", "gitleaks", "trufflehog"]
    assert done["not_scanned"] == [] and done["has_sbom"]
    assert {f["cve"] for f in done["findings"]} == {None, "CVE-2021-23337"}  # type: ignore[attr-defined]
    download = world.client.get(f"/api/v1/sweeps/{done['id']}/sbom")
    assert download.json() == {"bomFormat": "CycloneDX"}
    assert download.headers["content-disposition"].startswith("attachment")
    for person, status in (("auditor", 200), ("bystander", 403), ("outsider", 404)):
        world.act_as(person)
        assert world.client.get(f"/api/v1/sweeps/{done['id']}/sbom").status_code == status


def checked(number: int, status: str, was_checked: bool = True) -> dict[str, object]:
    return finding(
        number,
        rule_id="trufflehog:Github",
        proof_status=status,
        proof_reason=f"Checked: {status}.",
        checked=was_checked,
        fingerprint=f"{number + 500:064d}",
    )


def test_a_live_secret_confirms_the_same_finding_and_only_when_asked(
    world: World, sandbox: dict[str, object]
) -> None:
    asset = add_asset(world)
    run(world, start(world, asset).json()[0]["id"])
    assert sandbox["verify_hosts"] is None

    edit = {**REPO, "verify_secrets": True}
    edit.pop("kind")
    assert call(world, "PATCH", f"/api/v1/assets/{asset}", edit).status_code == 200
    sandbox["checked"] = [checked(1, "confirmed")]
    done = run(world, start(world, asset).json()[0]["id"])
    assert "api.github.com" in sandbox["verify_hosts"]  # type: ignore[operator]
    assert len(done["findings"]) == 1  # type: ignore[arg-type]
    only = done["findings"][0]  # type: ignore[index]
    assert (only["rule_id"], only["proof_status"]) == ("github-pat", "confirmed")

    # A later Sweep that could not check does not undo it. A real answer does.
    sandbox["checked"] = [checked(1, "unconfirmed", was_checked=False)]
    done = run(world, start(world, asset).json()[0]["id"])
    assert done["findings"][0]["proof_status"] == "confirmed"  # type: ignore[index]
    sandbox["checked"] = [checked(1, "unconfirmed")]
    done = run(world, start(world, asset).json()[0]["id"])
    assert done["findings"][0]["proof_status"] == "unconfirmed"  # type: ignore[index]


def test_a_secret_only_one_scanner_saw_is_kept(world: World, sandbox: dict[str, object]) -> None:
    sandbox["checked"] = [checked(7, "unconfirmed")]
    done = run(world, start(world, add_asset(world)).json()[0]["id"])
    assert sorted(f["line"] for f in done["findings"]) == [1, 7]  # type: ignore[attr-defined]


def test_two_kinds_of_secret_on_one_line_stay_two_findings(
    world: World, sandbox: dict[str, object]
) -> None:
    other = checked(1, "confirmed")
    other["rule_id"] = "trufflehog:Stripe"
    sandbox["checked"] = [other]
    done = run(world, start(world, add_asset(world)).json()[0]["id"])
    proofs = {f["rule_id"]: f["proof_status"] for f in done["findings"]}  # type: ignore[attr-defined]
    assert proofs == {"github-pat": "unconfirmed", "trufflehog:Stripe": "confirmed"}


def test_a_control_character_does_not_lose_the_sweep(
    world: World, sandbox: dict[str, object]
) -> None:
    sandbox["findings"] = [finding(1, evidence="a\x00b", path="p\x00.py")]
    done = run(world, start(world, add_asset(world)).json()[0]["id"])
    assert done["status"] == "finished"
    assert done["findings"][0]["evidence"] == "ab"  # type: ignore[index]
