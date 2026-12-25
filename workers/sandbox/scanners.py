"""Finds scanners by their manifest, so adding one is adding a folder."""

import json
from pathlib import Path

from pydantic import BaseModel

SCANNERS = Path(__file__).resolve().parents[2] / "scanners"


class Manifest(BaseModel):
    name: str
    engine: str
    engine_version: str
    image: str
    scan_type: str
    asset_kinds: list[str]


def scanners_for(kind: str, scan_types: list[str]) -> list[Manifest]:
    found = []
    for path in sorted(SCANNERS.glob("*/manifest.json")):
        manifest = Manifest.model_validate(json.loads(path.read_text()))
        if kind in manifest.asset_kinds and manifest.scan_type in scan_types:
            found.append(manifest)
    return found
