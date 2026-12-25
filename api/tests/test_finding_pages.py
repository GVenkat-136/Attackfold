"""One finding's page and a Sweep's component list: what they say and who may read them."""

import uuid

from sqlalchemy import select

from shared.db import Finding, ScannerRun
from test_assets import call  # noqa: F401
from test_hubs_and_scopes import World
from test_sweeps import add_asset, finding, queue, run, sandbox, start, world  # noqa: F401

DEPENDENCY = finding(
    7,
    rule_id="CVE-2021-23337",
    cve="CVE-2021-23337",
    title="lodash 4.17.20: Command injection",
    path="package-lock.json",
    line=0,
    commit=None,
)


def test_a_finding_says_where_and_when_it_was_seen(
    world: World,  # noqa: F811
    sandbox: dict[str, object],  # noqa: F811
) -> None:
    sweep = start(world, add_asset(world)).json()[0]["id"]
    run(world, sweep)
    found = world.db.scalars(select(Finding)).one()
    url = f"/api/v1/findings/{found.id}"
    detail = world.client.get(url).json()
    assert (detail["is_current"], detail["first_seen"]["sweep_id"]) == (True, sweep)
    assert detail["last_seen"]["sweep_id"] == sweep
    assert detail["target"] == "https://github.com/acme/shop"
    assert world.client.get(f"/api/v1/findings/{uuid.uuid4()}").status_code == 404
    for person, status in (("auditor", 200), ("bystander", 403), ("outsider", 404)):
        world.act_as(person)
        assert world.client.get(url).status_code == status
        assert world.client.get(f"/api/v1/sweeps/{sweep}/components").status_code == status


def test_components_carry_their_files_licenses_and_vulnerabilities(
    world: World,  # noqa: F811
    sandbox: dict[str, object],  # noqa: F811
) -> None:
    sandbox["dependencies"] = [DEPENDENCY]
    asset = add_asset(world, scan_types=["dependencies"])
    sweep = start(world, asset).json()[0]["id"]
    run(world, sweep)
    empty = world.client.get(f"/api/v1/sweeps/{sweep}/components").json()
    assert (empty["available"], empty["components"]) == (True, [])

    stored = world.db.query(ScannerRun).filter(ScannerRun.sbom.is_not(None)).one()
    stored.sbom = {
        "components": [
            {"bom-ref": "app", "type": "application", "name": "package-lock.json"},
            {
                "bom-ref": "a",
                "type": "library",
                "name": "express",
                "version": "4.0.0",
                "purl": "pkg:npm/express@4.0.0",
            },
            {
                "bom-ref": "b",
                "type": "library",
                "name": "lodash",
                "version": "4.17.20",
                "purl": "pkg:npm/lodash@4.17.20",
                "licenses": [{"license": {"id": "MIT"}}],
            },
        ],
        "dependencies": [{"ref": "app", "dependsOn": ["a"]}, {"ref": "a", "dependsOn": ["b"]}],
    }
    world.db.commit()
    listed = world.client.get(f"/api/v1/sweeps/{sweep}/components").json()["components"]
    # The vulnerable one first, found through the package that needs it.
    assert [c["name"] for c in listed] == ["lodash", "express"]
    lodash = listed[0]
    assert (lodash["files"], lodash["licenses"]) == (["package-lock.json"], ["MIT"])
    assert [v["advisory"] for v in lodash["vulnerabilities"]] == ["CVE-2021-23337"]
    assert listed[1]["vulnerabilities"] == []
