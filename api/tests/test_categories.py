"""What the platform says it can scan must match what it really can."""

from shared.capabilities import CATALOGUE
from shared.db import Category
from shared.scanners import manifests
from test_assets import call, queue, world  # noqa: F401 - the fixtures
from test_hubs_and_scopes import World

URL = "/api/v1/asset-categories"


def test_all_six_categories_are_listed(world: World) -> None:  # noqa: F811
    listed = call(world, "GET", URL).json()
    assert [item["category"] for item in listed] == [item.value for item in Category]
    assert set(CATALOGUE) == set(Category)


def test_only_what_a_scanner_supports_is_available(world: World) -> None:  # noqa: F811
    listed = {item["category"]: item["assessments"] for item in call(world, "GET", URL).json()}
    available = {
        (category, item["scan_type"], item["approach"])
        for category, assessments in listed.items()
        for item in assessments
        if item["available"]
    }
    # Only repositories can be scanned today, in any category that lists source code.
    scanned = {kind for manifest in manifests() for kind in manifest.asset_kinds}
    assert scanned == {"repository"}
    with_code = (
        "web_application",
        "api",
        "mobile_application",
        "infrastructure",
        "ai_application",
        "code_project",
    )
    assert available == {
        (category, scan, "source")
        for category in with_code
        for scan in ("code", "secrets", "dependencies", "containers_sbom")
    }


def test_signing_in_is_required(world: World) -> None:  # noqa: F811
    world.client.cookies.clear()
    assert world.client.get(URL).status_code == 401
