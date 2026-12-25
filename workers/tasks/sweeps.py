import logging
import uuid
from datetime import UTC, datetime

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from shared.db import Asset, Finding, ScannerRun, Sweep, SweepFinding, SweepStatus
from shared.findings import FindingData, ProofStatus, ScannerResult
from shared.scanners import Manifest, scanners_for
from shared.sweeps import TASK_NAME, clone_url, sweep_state
from workers.app import app
from workers.database import get_engine
from workers.sandbox import docker
from workers.tasks.merge import merge

logger = logging.getLogger(__name__)
ATTEMPTS = 2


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


def save_findings(db: Session, sweep: Sweep, scanner: str, findings: list[FindingData]) -> None:
    """One issue stays one row. Its status is kept when a later Sweep sees it again."""
    # Two Sweeps of one Asset take turns, so they cannot add the same finding twice.
    db.get(Asset, sweep.asset_id, with_for_update=True)
    known = {
        finding.fingerprint: finding
        for finding in db.scalars(
            select(Finding).where(
                Finding.asset_id == sweep.asset_id, Finding.target == sweep.target
            )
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
        except docker.SandboxError as error:
            problem = error
        except ValidationError:
            problem = docker.SandboxError("The scanner returned results we could not read.")
    raise problem


def execute(db: Session, sweep_id: uuid.UUID) -> None:
    docker.remove_left_overs()
    sweep = _claim(db, sweep_id)
    if sweep is None:
        return
    asset = db.get_one(Asset, sweep.asset_id)
    url = clone_url(sweep.target)
    manifests = scanners_for(asset.kind.value, asset.scan_types)
    run_id = sweep.id.hex[:16]
    try:
        if url is None or not manifests:
            raise docker.SandboxError("This Asset cannot be scanned yet.")
        with docker.fetched_repository(run_id, url, sweep.version) as source:
            sweep.commit_sha = source.commit
            failures, notes = [], []
            results: dict[str, list[FindingData]] = {}
            for manifest in manifests:
                run = ScannerRun(
                    sweep_id=sweep.id,
                    scanner=manifest.name,
                    engine_version=manifest.engine_version,
                    status=SweepStatus.FINISHED,
                )
                db.add(run)
                try:
                    result = _scan(manifest, run_id, source, sweep.verify_secrets)
                    run.raw = [record.model_dump() for record in result.raw]
                    results[manifest.name] = result.output.findings
                    run.truncated = result.output.truncated
                    run.sbom = result.output.sbom
                    if result.output.truncated:
                        notes.append("There were too many results. Only the first 5,000 were kept.")
                except docker.SandboxError as error:
                    run.status = SweepStatus.FAILED
                    failures.append(f"{manifest.label}: {error}")
            for manifest in manifests:
                checked = manifest.confirms
                if checked in results and manifest.name in results:
                    results[checked], results[manifest.name] = merge(
                        results[checked], results[manifest.name]
                    )
            for name, findings in results.items():
                save_findings(db, sweep, name, findings)
        sweep.status = (
            SweepStatus.FAILED if len(failures) == len(manifests) else SweepStatus.FINISHED
        )
        problems = failures + notes
        sweep.message = problems[0] if problems else None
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
