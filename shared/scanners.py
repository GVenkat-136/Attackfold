"""Finds scanners by their manifest, so adding one is adding a folder."""

import json
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

SCANNERS = Path(__file__).resolve().parents[1] / "scanners"


class Manifest(BaseModel):
    name: str
    label: str
    engine: str
    engine_version: str
    image: str
    scan_types: list[str]
    asset_kinds: list[str]
    # Keeps a downloaded database, refreshed by a separate container.
    updates_database: bool = False
    # The scanner whose findings this one checks, so both report one issue once.
    confirms: str | None = None
    # Providers it may ask whether a secret works, when the Asset allows it.
    verify_hosts: list[str] = []


@lru_cache
def manifests() -> tuple[Manifest, ...]:
    return tuple(
        Manifest.model_validate(json.loads(path.read_text()))
        for path in sorted(SCANNERS.glob("*/manifest.json"))
    )


def scanners_for(target_type: str, scan_types: list[str]) -> list[Manifest]:
    # A manifest's `asset_kinds` are the target types it can scan.
    return [
        manifest
        for manifest in manifests()
        if target_type in manifest.asset_kinds and set(manifest.scan_types) & set(scan_types)
    ]
