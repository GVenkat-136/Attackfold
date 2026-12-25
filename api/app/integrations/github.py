"""The few GitHub calls made while connecting. The user's token is never stored."""

from typing import Any

import httpx2
from pydantic import BaseModel

from app.core.settings import ApiSettings

API = "https://api.github.com"
# Ten pages of a hundred.
MAX_PAGES = 10


class GitHubError(Exception):
    pass


class Repository(BaseModel):
    id: int
    name: str
    private: bool


class Installation(BaseModel):
    installation_id: int
    account: str
    repositories: list[Repository]


class GitHubClient:
    def __init__(self, client_id: str, client_secret: str, slug: str) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self.slug = slug

    def authorize_url(self, state: str) -> str:
        return str(
            httpx2.URL(
                "https://github.com/login/oauth/authorize",
                params={"client_id": self.client_id, "state": state},
            )
        )

    def install_url(self, state: str) -> str:
        base = f"https://github.com/apps/{self.slug}/installations/new"
        return str(httpx2.URL(base, params={"state": state}))

    def _pages(self, http: httpx2.Client, path: str, key: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for page in range(1, MAX_PAGES + 1):
            response = http.get(path, params={"per_page": 100, "page": page})
            response.raise_for_status()
            batch = response.json()[key]
            items += batch
            if len(batch) < 100:
                break
        return items

    def installations_for(self, code: str) -> list[Installation]:
        """The installations, and the repositories in each, that this person can open."""
        try:
            with httpx2.Client(timeout=15) as http:
                answer = http.post(
                    "https://github.com/login/oauth/access_token",
                    headers={"Accept": "application/json"},
                    data={
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "code": code,
                    },
                )
                answer.raise_for_status()
                token = answer.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
            with httpx2.Client(base_url=API, headers=headers, timeout=15) as http:
                found = []
                for item in self._pages(http, "/user/installations", "installations"):
                    number = int(item["id"])
                    repositories = self._pages(
                        http, f"/user/installations/{number}/repositories", "repositories"
                    )
                    found.append(
                        Installation(
                            installation_id=number,
                            account=item["account"]["login"],
                            repositories=[
                                Repository(id=r["id"], name=r["full_name"], private=r["private"])
                                for r in repositories
                            ],
                        )
                    )
                return found
        except (httpx2.HTTPError, KeyError, TypeError, ValueError) as error:
            # The type only: a message could carry the code or a token.
            raise GitHubError(type(error).__name__) from None


def get_github() -> GitHubClient | None:
    from app.core.settings import get_settings

    settings: ApiSettings = get_settings()
    if not (
        settings.github_client_id and settings.github_client_secret and settings.github_app_slug
    ):
        return None
    secret = settings.github_client_secret.get_secret_value()
    return GitHubClient(settings.github_client_id, secret, settings.github_app_slug)
