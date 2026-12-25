"""Short-lived tokens for reading one repository."""

import time
import uuid
from pathlib import Path

import httpx2
from joserfc import jwt
from joserfc.jwk import RSAKey
from sqlalchemy.orm import Session

from shared.github import connected_repository
from workers.sandbox.docker import SandboxError
from workers.settings import get_settings

API = "https://api.github.com"
REFUSED = (
    "We could not get access from GitHub. Check that the app is still installed for this "
    "repository, then connect GitHub again on the Integrations page."
)


def _app_token() -> str:
    settings = get_settings()
    if not (settings.github_app_id and settings.github_app_private_key_file):
        raise SandboxError("GitHub is not set up on this server yet.")
    try:
        key = RSAKey.import_key(
            Path(settings.github_app_private_key_file).expanduser().read_bytes()
        )
    except (OSError, ValueError) as error:
        raise SandboxError("The GitHub App key on this server cannot be read.") from error
    now = int(time.time())
    claims = {"iss": settings.github_app_id, "iat": now - 60, "exp": now + 540}
    return jwt.encode({"alg": "RS256"}, claims, key)


def installation_token(installation_id: int, repository_id: int) -> str:
    """Read access to one repository's contents, which GitHub ends within an hour."""
    headers = {
        "Authorization": f"Bearer {_app_token()}",
        "Accept": "application/vnd.github+json",
    }
    body = {"repository_ids": [repository_id], "permissions": {"contents": "read"}}
    try:
        response = httpx2.post(
            f"{API}/app/installations/{installation_id}/access_tokens",
            headers=headers,
            json=body,
            timeout=15,
        )
        response.raise_for_status()
        return str(response.json()["token"])
    except (httpx2.HTTPError, KeyError, ValueError) as error:
        raise SandboxError(REFUSED) from error


def token_for(db: Session, hub_id: uuid.UUID, target: str) -> str | None:
    """A token when this Hub has connected the repository and it is private."""
    found = connected_repository(db, hub_id, target)
    if found is None or not found.private:
        return None
    return installation_token(found.installation_id, found.repository_id)
