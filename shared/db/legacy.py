"""Columns that moved to `targets`. Kept until the move has proven itself.

Nothing reads or writes them. Downgrading past 0015 fills them from the targets.
"""

from sqlalchemy import JSON, DateTime, Integer, String, false
from sqlalchemy.orm import Mapped, mapped_column


def _old(*args: object) -> Mapped[object]:
    return mapped_column(*args, nullable=True, deferred=True)  # type: ignore[arg-type]


class LegacyAssetColumns:
    old_target: Mapped[object] = _old("target", String(2048))
    old_platform: Mapped[object] = _old("platform", String(16))
    old_environment: Mapped[object] = _old("environment", String(12))
    old_exposure: Mapped[object] = _old("exposure", String(10))
    old_scan_types: Mapped[object] = _old("scan_types", JSON)
    old_verify_secrets: Mapped[bool] = mapped_column(
        "verify_secrets", server_default=false(), deferred=True
    )
    old_verification_token: Mapped[object] = _old("verification_token", String(64))
    old_verification_status: Mapped[object] = _old("verification_status", String(20))
    old_verification_message: Mapped[object] = _old("verification_message", String(300))
    old_verified_at: Mapped[object] = _old("verified_at", DateTime(timezone=True))
    old_verified_target: Mapped[object] = _old("verified_target", String(2048))
    old_check_requested_at: Mapped[object] = _old("check_requested_at", DateTime(timezone=True))
    old_check_window_started_at: Mapped[object] = _old(
        "check_window_started_at", DateTime(timezone=True)
    )
    old_checks_in_window: Mapped[object] = _old("checks_in_window", Integer)
