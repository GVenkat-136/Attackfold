import logging
import time
import uuid
from datetime import UTC, datetime

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from shared.db import (
    Asset,
    Finding,
    FindingEvent,
    ScannerRun,
    Scope,
    Sweep,
    SweepFinding,
    SweepStatus,
    Target,
)
from shared.findings import FindingData, FindingStatus, ProofStatus, ScannerResult
from shared.scanners import Manifest, scanners_for
from shared.sweeps import TASK_NAME, clone_url, sweep_state
from workers.app import app
from workers.database import get_engine
from workers.integrations.github import token_for
from workers.sandbox import docker
from workers.tasks.merge import merge

logger = logging.getLogger(__name__)
ATTEMPTS = 2
# No scanner starts after this, which leaves room before the job's own limit.
SCANNING_SECONDS = 30 * 60


def _claim(db: Session, sweep_id: uuid.UUID) -> Sweep | None:
    """Takes a queued Sweep once, however often the job is delivered."""
    sweep = db.get(Sweep, sweep_id, with_for_update=True)
    if sweep is None or sweep_state(sweep, datetime.now(UTC)) is not SweepStatus.QUEUED:
        db.rollback()
        return None
    sweep.status = SweepStatus.RUNNING
    sweep.started_at = datetime.now(UTC)
    db.commit()
    return sweep


def _reopen_if_back(db: Session, sweep: Sweep, finding: Finding, data: FindingData) -> None:
    """Undoes "fixed" when this Sweep shows it is not. Other decisions are left alone."""
    if finding.scanner.startswith("secrets-"):
        # A revoked secret stays in history, so only one that still works counts.
        if data.proof_status is not ProofStatus.CONFIRMED:
            return
        reason = "The secret still works."
    else:
        # Another branch may simply not have the fix yet.
        branch = db.get_one(Target, sweep.target_id).branch
        if sweep.version != branch:
            return
        reason = f"Found again on {branch or 'the default branch'}."
    marked = db.scalar(
        select(func.max(FindingEvent.created_at)).where(FindingEvent.finding_id == finding.id)
    )
    # A Sweep asked for before the fix was marked may have scanned the old code.
    if marked is not None and sweep.created_at <= marked:
        return
    db.add(
        FindingEvent(
            finding_id=finding.id,
            from_status=finding.status,
            to_status=FindingStatus.OPEN,
            reason=reason,
            # Not the default: that is when the transaction began, before the scan.
            created_at=func.clock_timestamp(),
        )
    )
    finding.status = FindingStatus.OPEN
    finding.revision += 1


def save_findings(db: Session, sweep: Sweep, scanner: str, findings: list[FindingData]) -> None:
    """One issue stays one row. Its status is kept when a later Sweep sees it again."""
    # Two Sweeps of one Asset take turns, so they cannot add the same finding twice.
    # "No key update", so it does not also block a new Sweep of the Asset from being added.
    db.get(Asset, sweep.asset_id, with_for_update={"key_share": True})
    known = {
        finding.fingerprint: finding
        # Locked, so a status someone is setting right now is not overwritten.
        for finding in db.scalars(
            select(Finding)
            .where(Finding.target_id == sweep.target_id, Finding.target == sweep.target)
            .order_by(Finding.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    }
    seen: set[str] = set()
    for data in findings:
        if data.fingerprint in seen:
            continue
        seen.add(data.fingerprint)
        values = data.model_dump(mode="python", exclude={"commit", "checked"})
        finding = known.get(data.fingerprint)
        if finding is None:
            finding = Finding(
                asset_id=sweep.asset_id,
                target_id=sweep.target_id,
                target=sweep.target,
                scanner=scanner,
                commit_sha=data.commit,
                **values,
            )
            db.add(finding)
        else:
            if finding.proof_status == ProofStatus.CONFIRMED and not data.checked:
                del values["proof_status"], values["proof_reason"]
            for name, value in values.items():
                setattr(finding, name, value)
            if finding.status == FindingStatus.FIXED:
                _reopen_if_back(db, sweep, finding, data)
        db.flush()
        db.add(SweepFinding(sweep_id=sweep.id, finding_id=finding.id))


def _scan(manifest: Manifest, run_id: str, source: docker.Source, verify: bool) -> ScannerResult:
    database = None
    if manifest.updates_database:
        docker.update_database(manifest.name, manifest.image)
        database = manifest.name
    problem = docker.SandboxError("The scanner failed.")
    for attempt in range(ATTEMPTS):
        try:
            name = f"{run_id}-{manifest.name}-{attempt}"
            hosts = manifest.verify_hosts if verify else None
            output = docker.run_scanner(name, manifest.image, source, database, hosts)
            return ScannerResult.model_validate_json(output)
        except docker.TookTooLong:
            raise
        except docker.SandboxError as error:
            problem = error
        except ValidationError:
            problem = docker.SandboxError("The scanner returned results we could not read.")
    raise problem


def _save(
    db: Session, sweep: Sweep, results: dict[str, list[FindingData]], runs: dict[str, ScannerRun]
) -> list[str]:
    """Stores what has finished, so a later failure or time limit cannot lose it."""
    problems = []
    for name, findings in results.items():
        try:
            with db.begin_nested():
                save_findings(db, sweep, name, findings)
        except SQLAlchemyError as error:
            logger.error("Saving %s for %s failed with %s", name, sweep.id, type(error).__name__)
            runs[name].status = SweepStatus.FAILED
            problems.append(f"{name}: We could not store its results.")
    db.commit()
    return problems


def _scan_all(db: Session, sweep: Sweep, manifests: list[Manifest], source: docker.Source) -> None:
    deadline = time.monotonic() + SCANNING_SECONDS
    # A scanner that checks another runs after it, and the two are saved together.
    ordered = sorted(manifests, key=lambda m: (m.confirms or m.name, m.confirms is not None))
    failures: list[str] = []
    notes: list[str] = []
    runs: dict[str, ScannerRun] = {}
    held: dict[str, list[FindingData]] = {}
    for at, manifest in enumerate(ordered):
        run = ScannerRun(
            sweep_id=sweep.id,
            scanner=manifest.name,
            engine_version=manifest.engine_version,
            status=SweepStatus.FINISHED,
        )
        db.add(run)
        runs[manifest.name] = run
        try:
            if time.monotonic() > deadline:
                raise docker.SandboxError("Not run, because the Sweep took too long.")
            result = _scan(manifest, sweep.id.hex[:16], source, sweep.verify_secrets)
            run.raw = [record.model_dump() for record in result.raw]
            run.truncated = result.output.truncated or result.output.skipped > 0
            run.sbom = result.output.sbom
            held[manifest.name] = result.output.findings
            if result.output.truncated:
                notes.append(f"{manifest.label}: Only the first 5,000 results were kept.")
            if result.output.skipped:
                notes.append(
                    f"{manifest.label}: {result.output.skipped} files could not be checked."
                )
        except docker.SandboxError as error:
            run.status = SweepStatus.FAILED
            failures.append(f"{manifest.label}: {error}")
        checked = manifest.confirms
        if checked in held and manifest.name in held:
            held[checked], held[manifest.name] = merge(held[checked], held[manifest.name])
        waiting = at + 1 < len(ordered) and ordered[at + 1].confirms == manifest.name
        if not waiting:
            failures += _save(db, sweep, held, runs)
            held = {}
    failed = sum(run.status is SweepStatus.FAILED for run in runs.values())
    sweep.status = SweepStatus.FAILED if failed == len(manifests) else SweepStatus.FINISHED
    # One of each at most, so a note about missing results is never pushed out.
    sweep.message = " ".join(notes[:1] + failures[:1])[:300] or None


def execute(db: Session, sweep_id: uuid.UUID) -> None:
    docker.remove_left_overs()
    sweep = _claim(db, sweep_id)
    if sweep is None:
        return
    asset = db.get_one(Asset, sweep.asset_id)
    target = db.get_one(Target, sweep.target_id)
    url = clone_url(sweep.target)
    manifests = scanners_for(target.type.value, target.scan_types)
    run_id = sweep.id.hex[:16]
    try:
        if url is None or not manifests:
            raise docker.SandboxError("This Asset cannot be scanned yet.")
        hub_id = db.scalars(select(Scope.hub_id).where(Scope.id == asset.scope_id)).one()
        token = token_for(db, hub_id, sweep.target)
        with docker.fetched_repository(run_id, url, sweep.version, token) as source:
            sweep.commit_sha = source.commit
            _scan_all(db, sweep, manifests, source)
    except docker.SandboxError as error:
        sweep.status, sweep.message = SweepStatus.FAILED, str(error)
    except Exception as error:  # noqa: BLE001 - any failure must end the Sweep
        # The type only: a message could carry part of the scanned content.
        logger.error("Sweep %s failed with %s", sweep_id, type(error).__name__)
        db.rollback()
        sweep = db.get(Sweep, sweep_id)
        if sweep is None:
            return  # Its Asset was deleted while it ran.
        sweep.status, sweep.message = SweepStatus.FAILED, "Something went wrong during the scan."
    sweep.finished_at = datetime.now(UTC)
    try:
        db.commit()
    except StaleDataError:
        db.rollback()  # Its Asset was deleted while it ran.


@app.task(name=TASK_NAME, soft_time_limit=3000, time_limit=3300, ignore_result=True)  # type: ignore[untyped-decorator]
def run_sweep(sweep_id: str) -> None:
    with Session(get_engine(), expire_on_commit=False) as db:
        execute(db, uuid.UUID(sweep_id))
