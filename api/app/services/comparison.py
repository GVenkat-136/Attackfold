import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.schemas.sweeps import Comparison, FindingSummary
from app.services.sweeps import findings_for, summarise
from shared.db import Finding, ScannerRun, Sweep, SweepFinding, SweepStatus


class CannotCompare(Exception):
    pass


def _seen(db: Session, sweep: Sweep) -> dict[uuid.UUID, str]:
    """Each finding the Sweep saw, with the scanner that found it."""
    rows = db.execute(
        select(Finding.id, Finding.scanner)
        .join(SweepFinding, SweepFinding.finding_id == Finding.id)
        .where(SweepFinding.sweep_id == sweep.id)
    )
    return {finding_id: scanner for finding_id, scanner in rows}


def _scanners(db: Session, sweep: Sweep) -> tuple[set[str], set[str]]:
    """The scanners that finished, and those of them that dropped results."""
    runs = db.scalars(select(ScannerRun).where(ScannerRun.sweep_id == sweep.id)).all()
    finished = {run.scanner for run in runs if run.status is SweepStatus.FINISHED}
    return finished, {run.scanner for run in runs if run.truncated}


def compare(db: Session, base: Sweep, head: Sweep, editable: set[uuid.UUID]) -> Comparison:
    if base.status is not SweepStatus.FINISHED or head.status is not SweepStatus.FINISHED:
        raise CannotCompare("Only finished Sweeps can be compared.")
    if (base.target_id, base.target) != (head.target_id, head.target):
        raise CannotCompare("These Sweeps scanned different repository addresses.")
    before, after = _seen(db, base), _seen(db, head)
    base_done, base_cut = _scanners(db, base)
    head_done, head_cut = _scanners(db, head)
    groups: dict[str, list[uuid.UUID]] = {
        "new": [], "fixed": [], "unchanged": [], "not_compared": []
    }  # fmt: skip
    for finding_id, scanner in (before | after).items():
        if scanner not in base_done & head_done:
            group = "not_compared"
        elif finding_id in before and finding_id in after:
            group = "unchanged"
        elif finding_id in after:
            group = "not_compared" if scanner in base_cut else "new"
        else:
            group = "not_compared" if scanner in head_cut else "fixed"
        groups[group].append(finding_id)

    def listed(name: str) -> list[FindingSummary]:
        return findings_for(db, groups[name], editable)

    first, second = summarise(db, [base, head])
    return Comparison(
        base=first,
        head=second,
        new=listed("new"),
        fixed=listed("fixed"),
        unchanged=listed("unchanged"),
        not_compared=listed("not_compared"),
    )
