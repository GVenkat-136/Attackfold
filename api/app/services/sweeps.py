import uuid
from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, case, func, select
from sqlalchemy.orm import Session

from app.core.permissions import HubAccess, ScopeAccess
from app.core.queue import TaskQueue
from app.schemas.findings import AssetOption
from app.schemas.sweeps import (
    FindingSummary,
    ScannerState,
    SeverityCounts,
    SweepDetail,
    SweepSummary,
)
from app.services.audit import record
from app.services.plans import effective_plan
from shared.db import (
    Asset,
    AuditLog,
    Finding,
    Hub,
    Plan,
    Role,
    ScannerRun,
    ScanType,
    Scope,
    ScopeMember,
    Sweep,
    SweepFinding,
    SweepStatus,
    Target,
    TargetType,
    User,
)
from shared.findings import FindingStatus, Severity
from shared.scanners import manifests, scanners_for
from shared.sweeps import TASK_NAME, clone_url, is_active, sweep_state, valid_version

SEVERITY_ORDER = ("critical", "high", "medium", "low", "info")


class CannotSweep(Exception):
    pass


class LimitReached(Exception):
    pass


class QueueDown(Exception):
    pass


def _check_limits(db: Session, user_id: uuid.UUID, hub: Hub, now: datetime, wanted: int) -> None:
    # Locking the person stops two requests from both taking the last place.
    db.scalars(select(User.id).where(User.id == user_id).with_for_update()).one()
    plan_name = db.scalars(select(Plan.name).where(Plan.id == hub.plan_id)).one()
    name, _ = effective_plan(plan_name, hub.trial_ends_at)
    limits = db.scalars(select(Plan.limits).where(Plan.name == name)).one()
    running = db.scalar(
        select(func.count(Sweep.id)).where(Sweep.requested_by == user_id, is_active(now))
    )
    # Counted from the audit log, which outlives a deleted Asset.
    today = db.scalar(
        select(func.count(AuditLog.id)).where(
            AuditLog.actor_id == user_id,
            AuditLog.action == "sweep.requested",
            AuditLog.created_at > now - timedelta(days=1),
        )
    )
    upgrade = " Pro allows more." if name == "free" else ""
    if (running or 0) + wanted > limits["concurrent_sweeps"]:
        raise LimitReached(
            f"Your {name.title()} plan runs {limits['concurrent_sweeps']} Sweeps at a time. "
            f"Wait for one to finish.{upgrade}"
        )
    if (today or 0) + wanted > limits["sweeps_per_day"]:
        raise LimitReached(
            f"Your {name.title()} plan allows {limits['sweeps_per_day']} Sweeps a day.{upgrade}"
        )


def scan_target(asset: Asset, target_id: uuid.UUID | None = None) -> Target:
    """The repository asked for, or the Asset's first one."""
    if target_id is not None:
        found = next((target for target in asset.targets if target.id == target_id), None)
    else:
        primary = asset.primary
        found = next(
            (target for target in asset.targets if target.type is TargetType.REPOSITORY), primary
        )
        if primary is not None and primary.type is TargetType.REPOSITORY:
            found = primary
    if found is None:
        raise CannotSweep("Add a repository to this Asset to scan it.")
    return found


def check_scannable(target: Target) -> None:
    if not scanners_for(target.type.value, target.scan_types):
        raise CannotSweep("There is no scanner yet for the scan types of this Asset.")
    if clone_url(target.address) is None:
        raise CannotSweep("Only public GitHub, GitLab and Bitbucket repositories can be scanned.")


def start_sweeps(
    db: Session,
    user_id: uuid.UUID,
    asset: Asset,
    access: ScopeAccess,
    queue: TaskQueue,
    versions: list[str],
    target_id: uuid.UUID | None = None,
) -> list[Sweep]:
    """One Sweep for each version asked for, or one for the default branch."""
    target = scan_target(asset, target_id)
    check_scannable(target)
    if not all(map(valid_version, versions)):
        raise CannotSweep("That is not a branch or tag name.")
    # Asking for no version means the target's own branch.
    wanted: list[str | None] = list(dict.fromkeys(versions)) or [target.branch]
    _check_limits(db, user_id, access.hub, datetime.now(UTC), len(wanted))
    created = []
    for version in wanted:
        sweep = Sweep(
            asset_id=asset.id,
            requested_by=user_id,
            target_id=target.id,
            target=target.address,
            version=version,
            verify_secrets=target.verify_secrets,
        )
        db.add(sweep)
        db.flush()
        detail = {"asset_id": str(asset.id), "target": target.address, "version": version or ""}
        record(db, user_id, "sweep.requested", "sweep", sweep.id, detail)
        created.append(sweep)
    db.commit()
    for sweep in created:
        try:
            queue.send(TASK_NAME, [str(sweep.id)])
        except Exception as error:
            for unsent in created[created.index(sweep) :]:
                unsent.status = SweepStatus.FAILED
                unsent.message = "We could not start the Sweep. Try again shortly."
            db.commit()
            raise QueueDown from error
    return created


def visible_scope_ids(db: Session, user_id: uuid.UUID, access: HubAccess) -> Select[uuid.UUID]:
    """A Hub Owner sees every Scope. Everyone else sees the ones they were added to."""
    query = select(Scope.id).where(Scope.hub_id == access.hub.id)
    if access.role is Role.OWNER:
        return query
    return query.join(ScopeMember, ScopeMember.scope_id == Scope.id).where(
        ScopeMember.user_id == user_id
    )


def summarise(db: Session, sweeps: Iterable[Sweep]) -> list[SweepSummary]:
    sweeps = list(sweeps)
    ids = [sweep.id for sweep in sweeps]
    counted = db.execute(
        select(SweepFinding.sweep_id, Finding.severity, func.count())
        .join(Finding, Finding.id == SweepFinding.finding_id)
        .where(SweepFinding.sweep_id.in_(ids))
        .group_by(SweepFinding.sweep_id, Finding.severity)
    )
    counts: dict[uuid.UUID, dict[str, int]] = defaultdict(dict)
    for sweep_id, severity, number in counted:
        counts[sweep_id][severity] = number
    requesters = select(User.id, User.name).where(
        User.id.in_([sweep.requested_by for sweep in sweeps])
    )
    people: dict[uuid.UUID, str] = {user_id: name for user_id, name in db.execute(requesters)}
    names = {
        asset_id: (asset_name, scope_id, scope_name)
        for asset_id, asset_name, scope_id, scope_name in db.execute(
            select(Asset.id, Asset.name, Scope.id, Scope.name)
            .join(Scope, Scope.id == Asset.scope_id)
            .where(Asset.id.in_([sweep.asset_id for sweep in sweeps]))
        )
    }
    now = datetime.now(UTC)
    result = []
    for sweep in sweeps:
        asset_name, scope_id, scope_name = names[sweep.asset_id]
        status = sweep_state(sweep, now)
        message = sweep.message
        if status is SweepStatus.FAILED and message is None:
            message = "The Sweep did not finish. Run it again."
        result.append(
            SweepSummary(
                id=sweep.id,
                asset_id=sweep.asset_id,
                asset_name=asset_name,
                target_id=sweep.target_id,
                target=sweep.target,
                scope_id=scope_id,
                scope_name=scope_name,
                status=status,
                version=sweep.version,
                commit=sweep.commit_sha,
                message=message,
                created_at=sweep.created_at,
                finished_at=sweep.finished_at,
                finding_count=sum(counts.get(sweep.id, {}).values()),
                severities=SeverityCounts(**counts.get(sweep.id, {})),
                requested_by=people[sweep.requested_by],
            )
        )
    return result


def asset_sweeps(
    db: Session, asset_id: uuid.UUID, target_id: uuid.UUID | None = None
) -> list[SweepSummary]:
    query = select(Sweep).where(Sweep.asset_id == asset_id).order_by(Sweep.created_at.desc())
    if target_id:
        query = query.where(Sweep.target_id == target_id)
    return summarise(db, db.scalars(query.limit(20)))


def hub_sweeps(db: Session, user_id: uuid.UUID, access: HubAccess) -> list[SweepSummary]:
    query = (
        select(Sweep)
        .join(Asset, Asset.id == Sweep.asset_id)
        .where(Asset.scope_id.in_(visible_scope_ids(db, user_id, access)))
        .order_by(Sweep.created_at.desc())
        .limit(50)
    )
    return summarise(db, db.scalars(query))


def _findings(
    db: Session, query: Select[Finding, str, uuid.UUID, bool], editable: set[uuid.UUID]
) -> list[FindingSummary]:
    # The worst come first, so a long list never cuts them off.
    rank = case({name: at for at, name in enumerate(SEVERITY_ORDER)}, value=Finding.severity)
    rows = db.execute(query.order_by(rank, Finding.path, Finding.line).limit(500)).all()
    return [
        FindingSummary(
            id=f.id,
            asset_id=f.asset_id,
            asset_name=asset_name,
            severity=f.severity,
            title=f.title,
            rule_id=f.rule_id,
            scanner=f.scanner,
            cve=f.cve,
            cvss=f.cvss,
            path=f.path,
            line=f.line,
            commit=f.commit_sha,
            author=f.author,
            committed_at=f.committed_at,
            cwe=f.cwe,
            owasp=f.owasp,
            evidence=f.evidence,
            explanation=f.explanation,
            guidance=f.guidance,
            proof_status=f.proof_status,
            proof_reason=f.proof_reason,
            status=f.status,
            revision=f.revision,
            # An old address is history: nothing there can be acted on.
            can_change=current and scope_id in editable,
        )
        for f, asset_name, scope_id, current in rows
    ]


def _editable_scopes(db: Session, user_id: uuid.UUID, access: HubAccess) -> set[uuid.UUID]:
    """The Scopes where this person's role lets them change things."""
    if access.role is Role.OWNER:
        return set(db.scalars(select(Scope.id).where(Scope.hub_id == access.hub.id)))
    query = (
        select(ScopeMember.scope_id)
        .join(Scope, Scope.id == ScopeMember.scope_id)
        .where(
            Scope.hub_id == access.hub.id,
            ScopeMember.user_id == user_id,
            ScopeMember.role.in_((Role.OWNER, Role.OPERATOR)),
        )
    )
    return set(db.scalars(query))


def _hub_query(
    db: Session, user_id: uuid.UUID, access: HubAccess
) -> Select[Finding, str, uuid.UUID, bool]:
    return (
        select(Finding, Asset.name, Asset.scope_id, Finding.target == Target.address)
        .join(Asset, Asset.id == Finding.asset_id)
        .join(Target, Target.id == Finding.target_id)
        .where(
            Asset.scope_id.in_(visible_scope_ids(db, user_id, access)),
            Finding.target == Target.address,
        )
    )


def hub_findings(
    db: Session,
    user_id: uuid.UUID,
    access: HubAccess,
    status: FindingStatus | None = None,
    severity: Severity | None = None,
    category: str | None = None,
    asset_id: uuid.UUID | None = None,
) -> list[FindingSummary]:
    # Filtered here, before the list is cut off at its limit.
    query = _hub_query(db, user_id, access)
    if status:
        query = query.where(Finding.status == status)
    if severity:
        query = query.where(Finding.severity == severity)
    if category:
        query = query.where(Finding.scanner.startswith(f"{category}-", autoescape=True))
    if asset_id:
        query = query.where(Finding.asset_id == asset_id)
    return _findings(db, query, _editable_scopes(db, user_id, access))


def finding_assets(db: Session, user_id: uuid.UUID, access: HubAccess) -> list[AssetOption]:
    """The Assets that have findings, to filter by."""
    found = _hub_query(db, user_id, access).with_only_columns(Finding.asset_id)
    rows = db.execute(select(Asset.id, Asset.name).where(Asset.id.in_(found)).order_by(Asset.name))
    return [AssetOption(id=asset_id, name=name) for asset_id, name in rows]


def findings_for(
    db: Session, ids: list[uuid.UUID], editable: set[uuid.UUID]
) -> list[FindingSummary]:
    query = (
        select(Finding, Asset.name, Asset.scope_id, Finding.target == Target.address)
        .join(Asset, Asset.id == Finding.asset_id)
        .join(Target, Target.id == Finding.target_id)
        .where(Finding.id.in_(ids))
    )
    return _findings(db, query, editable)


def describe_sweep(db: Session, sweep: Sweep, access: ScopeAccess) -> SweepDetail:
    query = (
        select(Finding, Asset.name, Asset.scope_id, Finding.target == Target.address)
        .join(Asset, Asset.id == Finding.asset_id)
        .join(Target, Target.id == Finding.target_id)
        .join(SweepFinding, SweepFinding.finding_id == Finding.id)
        .where(SweepFinding.sweep_id == sweep.id)
    )
    target = db.get_one(Target, sweep.target_id)
    known = {manifest.name: manifest for manifest in manifests()}
    runs = db.scalars(
        select(ScannerRun).where(ScannerRun.sweep_id == sweep.id).order_by(ScannerRun.scanner)
    ).all()
    states = [
        ScannerState(
            label=known[run.scanner].label if run.scanner in known else run.scanner,
            engine=known[run.scanner].engine if run.scanner in known else run.scanner,
            engine_version=run.engine_version,
            status=run.status,
        )
        for run in runs
    ]
    covered = {
        scan_type
        for manifest in scanners_for(target.type.value, target.scan_types)
        for scan_type in manifest.scan_types
    }
    return SweepDetail(
        **summarise(db, [sweep])[0].model_dump(),
        hub_id=access.hub.id,
        can_run=access.can_manage_assets,
        scanners=states,
        checked_secrets=sweep.verify_secrets,
        not_scanned=[ScanType(chosen) for chosen in target.scan_types if chosen not in covered],
        has_sbom=any(run.sbom is not None for run in runs),
        findings=_findings(db, query, {access.scope.id} if access.can_manage_assets else set()),
    )
