"""Checks what a user may enter as an Asset's target."""

import ipaddress
import re
from urllib.parse import urlsplit, urlunsplit

from shared.db import AssetKind, ScanType

URL_KINDS = (AssetKind.REPOSITORY, AssetKind.WEB_APP, AssetKind.API, AssetKind.AI_MODEL)
SCAN_TYPES: dict[AssetKind, tuple[ScanType, ...]] = {
    AssetKind.REPOSITORY: (
        ScanType.SECRETS,
        ScanType.DEPENDENCIES,
        ScanType.CODE,
        ScanType.CONTAINERS_SBOM,
    ),
    AssetKind.WEB_APP: (ScanType.DYNAMIC,),
    AssetKind.API: (ScanType.DYNAMIC,),
    AssetKind.MOBILE_APP: (ScanType.MOBILE_ANALYSIS,),
    AssetKind.CLOUD_ACCOUNT: (ScanType.INFRASTRUCTURE,),
    AssetKind.AI_MODEL: (ScanType.RED_TEAMING,),
}
PLATFORMS: dict[AssetKind, dict[str, re.Pattern[str]]] = {
    AssetKind.MOBILE_APP: {
        "android": re.compile(r"[A-Za-z]\w*(\.[A-Za-z]\w*)+", re.ASCII),
        "ios": re.compile(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", re.ASCII),
    },
    AssetKind.CLOUD_ACCOUNT: {
        "aws": re.compile(r"\d{12}", re.ASCII),
        "azure": re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"),
        "gcp": re.compile(r"[a-z][a-z0-9-]{4,28}[a-z0-9]"),
    },
}
HOST_LABEL = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", re.ASCII)
PRIVATE_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa")


def _public_hostname(host: str) -> str:
    message = "Use a public domain name, not an IP address or a local name."
    try:
        host = host.rstrip(".").encode("idna").decode("ascii").lower()
        ipaddress.ip_address(host)
    except UnicodeError as error:
        raise ValueError(message) from error
    except ValueError:
        pass  # Not an IP address, which is what we want.
    else:
        raise ValueError(message)
    labels = host.split(".")
    if (
        len(host) > 253
        or len(labels) < 2
        or labels[-1].isdigit()
        # "0x7f.0x0.0x0.0x1" is an IP address written another way.
        or labels[-1].startswith("0x")
        or host.endswith(PRIVATE_SUFFIXES)
        or not all(HOST_LABEL.fullmatch(label) for label in labels)
    ):
        raise ValueError(message)
    return host


def _https_url(target: str) -> str:
    if any(char.isspace() or not char.isprintable() for char in target) or "\\" in target:
        raise ValueError("Enter an address without spaces or backslashes.")
    try:
        url = urlsplit(target)
        port = url.port
    except ValueError as error:
        raise ValueError("Enter a valid https address.") from error
    if url.scheme != "https" or not url.hostname:
        raise ValueError("Enter an address that starts with https://.")
    # These parts often carry passwords, tokens or keys, which we do not collect.
    if "@" in url.netloc or url.query or url.fragment or "?" in target or "#" in target:
        raise ValueError("Remove the user name, password and everything after ? or #.")
    host = _public_hostname(url.hostname)
    netloc = host if port in (None, 443) else f"{host}:{port}"
    return urlunsplit(("https", netloc, url.path.rstrip("/"), "", ""))


def clean_target(kind: AssetKind, target: str, platform: str | None) -> tuple[str, str | None]:
    """Returns the target and platform to store, or raises ValueError with a plain sentence."""
    target = target.strip()
    if kind in URL_KINDS:
        return _https_url(target), None
    pattern = PLATFORMS[kind].get(platform or "")
    if pattern is None:
        raise ValueError(
            "Choose a platform." if kind is AssetKind.MOBILE_APP else "Choose a provider."
        )
    if len(target) > 255 or not pattern.fullmatch(target):
        raise ValueError("That ID does not look right. Check it and try again.")
    return target, platform


def clean_scan_types(kind: AssetKind, scan_types: list[ScanType]) -> list[str]:
    allowed = SCAN_TYPES[kind]
    if not scan_types or any(item not in allowed for item in scan_types):
        raise ValueError("Choose at least one scan type that fits this kind of Asset.")
    return [item.value for item in allowed if item in scan_types]
