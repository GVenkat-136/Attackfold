import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Base


def _primary_target(context: Any) -> uuid.UUID:
    """An Asset's primary target shares its id."""
    asset_id: uuid.UUID = context.get_current_parameters()["asset_id"]
    return asset_id


def _target_link() -> Mapped[uuid.UUID | None]:
    return mapped_column(
        ForeignKey("targets.id", ondelete="SET NULL"), index=True, default=_primary_target
    )


class SweepStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    FINISHED = "finished"
    FAILED = "failed"


def _status_type() -> Enum:
    return Enum(
        SweepStatus,
        native_enum=False,
        length=16,
        create_constraint=True,
        name="status",
        values_callable=lambda items: [item.value for item in items],
    )


class Sweep(Base):
    __tablename__ = "sweeps"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    requested_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[SweepStatus] = mapped_column(_status_type(), default=SweepStatus.QUEUED)
    target_id: Mapped[uuid.UUID | None] = _target_link()
    # The address as it was when the Sweep was requested.
    target: Mapped[str] = mapped_column(String(2048))
    # Copied from the Asset when the Sweep was requested.
    verify_secrets: Mapped[bool] = mapped_column(default=False, server_default=false())
    # The branch or tag asked for. Empty means the default branch.
    version: Mapped[str | None] = mapped_column(String(200))
    commit_sha: Mapped[str | None] = mapped_column(String(64))
    message: Mapped[str | None] = mapped_column(String(300))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ScannerRun(Base):
    __tablename__ = "scanner_runs"

    sweep_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sweeps.id", ondelete="CASCADE"), index=True
    )
    scanner: Mapped[str] = mapped_column(String(50))
    engine_version: Mapped[str] = mapped_column(String(50))
    status: Mapped[SweepStatus] = mapped_column(_status_type())
    # Masked before it gets here.
    raw: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON)
    # Not every result was kept, so a missing finding does not mean it is fixed.
    truncated: Mapped[bool] = mapped_column(default=False, server_default=false())
    sbom: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (UniqueConstraint("asset_id", "target", "fingerprint"),)

    asset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"))
    target_id: Mapped[uuid.UUID | None] = _target_link()
    # The address it was found at. Findings from an old address are not shown.
    target: Mapped[str] = mapped_column(String(2048))
    scanner: Mapped[str] = mapped_column(String(50))
    rule_id: Mapped[str] = mapped_column(String(200))
    title: Mapped[str] = mapped_column(String(300))
    severity: Mapped[str] = mapped_column(String(10))
    cwe: Mapped[str | None] = mapped_column(String(20))
    owasp: Mapped[str | None] = mapped_column(String(100))
    cve: Mapped[str | None] = mapped_column(String(30))
    cvss: Mapped[float | None]
    path: Mapped[str] = mapped_column(String(1000))
    line: Mapped[int]
    commit_sha: Mapped[str | None] = mapped_column(String(64))
    author: Mapped[str | None] = mapped_column(String(200))
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    evidence: Mapped[str] = mapped_column(String(500))
    explanation: Mapped[str] = mapped_column(String(1000))
    guidance: Mapped[str] = mapped_column(String(1000))
    proof_status: Mapped[str] = mapped_column(String(12))
    proof_reason: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(16), default="open")
    # Goes up with each status change, so two people cannot overwrite each other.
    revision: Mapped[int] = mapped_column(default=0, server_default="0")
    fingerprint: Mapped[str] = mapped_column(String(64))


class FindingEvent(Base):
    """The history of a finding's status."""

    __tablename__ = "finding_events"

    finding_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("findings.id", ondelete="CASCADE"), index=True
    )
    # Empty when Attackfold reopened it.
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    from_status: Mapped[str] = mapped_column(String(16))
    to_status: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str] = mapped_column(String(500), default="")


class SweepFinding(Base):
    """Which findings each Sweep saw, so one issue stays one row over time."""

    __tablename__ = "sweep_findings"
    __table_args__ = (UniqueConstraint("sweep_id", "finding_id"),)

    sweep_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sweeps.id", ondelete="CASCADE"), index=True
    )
    finding_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("findings.id", ondelete="CASCADE"), index=True
    )
