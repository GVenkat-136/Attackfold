import base64
import hashlib
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx2
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from joserfc import jwt
from joserfc.jwk import RSAKey
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

from app.auth.google import build_google_client, get_google_client
from app.core.database import get_db
from app.core.settings import ApiSettings, get_settings
from app.main import app
from app.models import Base

APP_URL = "http://localhost:4700"
ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture(scope="session")
def database_url() -> str:
    """A separate *_test database on the same Postgres. Never the real one."""
    url = get_settings().database_url
    if url is None:
        pytest.fail("DATABASE_URL is not set in .env")
    real = make_url(url.get_secret_value())
    test = real.set(database=f"{real.database}_test")
    admin = create_engine(real, isolation_level="AUTOCOMMIT", hide_parameters=True)
    with admin.connect() as connection:
        exists = connection.scalar(
            text("select 1 from pg_database where datname = :name"), {"name": test.database}
        )
        if not exists:
            connection.execute(text(f'create database "{test.database}"'))
    admin.dispose()
    return test.render_as_string(hide_password=False)


def alembic_config(url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = url
    return config


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    command.upgrade(alembic_config(database_url), "head")
    engine = create_engine(database_url, hide_parameters=True)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    assert str(engine.url.database).endswith("_test")
    tables = ", ".join(name for name in Base.metadata.tables if name != "plans")
    with engine.begin() as connection:
        connection.execute(text(f"truncate {tables} cascade"))
    with Session(engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def settings() -> ApiSettings:
    return ApiSettings(
        app_base_url=APP_URL,
        session_secret=SecretStr("test-session-secret"),
        google_client_id="test-client-id",
        google_client_secret=SecretStr("test-client-secret"),
    )


class FakeGoogle:
    """Answers like Google and signs real ID tokens, so validation really runs."""

    def __init__(self) -> None:
        self.key = RSAKey.generate_key(2048, parameters={"kid": "test"}, private=True)
        self.challenge = ""
        self.nonce = ""
        self.claims: dict[str, Any] = {}

    def person(self, subject: str, email: str, **extra: Any) -> None:
        self.claims = {"sub": subject, "email": email, "email_verified": True, **extra}

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        if path.endswith("openid-configuration"):
            return httpx2.Response(
                200,
                json={
                    "issuer": "https://accounts.google.com",
                    "authorization_endpoint": "https://accounts.google.com/o/oauth2/v2/auth",
                    "token_endpoint": "https://oauth2.googleapis.com/token",
                    "jwks_uri": "https://www.googleapis.com/oauth2/v3/certs",
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )
        if path.endswith("certs"):
            return httpx2.Response(200, json={"keys": [self.key.as_dict(private=False)]})
        form = parse_qs(request.content.decode())
        digest = hashlib.sha256(form["code_verifier"][0].encode()).digest()
        if base64.urlsafe_b64encode(digest).rstrip(b"=").decode() != self.challenge:
            return httpx2.Response(400, json={"error": "invalid_grant"})
        claims = {
            "iss": "https://accounts.google.com",
            "aud": "test-client-id",
            "iat": 1_700_000_000,
            "exp": 4_000_000_000,
            "nonce": self.nonce,
            "name": "Test Person",
            **self.claims,
        }
        id_token = jwt.encode({"alg": "RS256", "kid": "test"}, claims, self.key)
        return httpx2.Response(
            200,
            json={"access_token": "unused", "token_type": "Bearer", "id_token": id_token},
        )


@pytest.fixture
def google() -> FakeGoogle:
    return FakeGoogle()


@pytest.fixture
def client(db: Session, settings: ApiSettings, google: FakeGoogle) -> Iterator[TestClient]:
    oauth_client = build_google_client(settings, transport=httpx2.MockTransport(google.handle))
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_google_client] = lambda: oauth_client
    with TestClient(app, base_url=APP_URL, follow_redirects=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def start_login(client: TestClient, google: FakeGoogle) -> dict[str, str]:
    """Follows the first half of sign-in and returns what was sent to Google."""
    response = client.get("/api/v1/auth/google/login")
    query = parse_qs(urlsplit(response.headers["location"]).query)
    sent = {name: values[0] for name, values in query.items()}
    google.challenge = sent["code_challenge"]
    google.nonce = sent["nonce"]
    return sent


def sign_in(client: TestClient, google: FakeGoogle) -> httpx2.Response:
    state = start_login(client, google)["state"]
    return client.get(f"/api/v1/auth/google/callback?code=test-code&state={state}")
