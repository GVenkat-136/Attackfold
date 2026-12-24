import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.logging import CALLBACK_PATH, HideCallbackQuery
from app.models import AuditLog, Base, Hub, HubMember, LoginSession, Role, User
from conftest import APP_URL, FakeGoogle, sign_in, start_login

FAILED = f"{APP_URL}/?auth_error=provider_failed"


def count(db: Session, model: type[Base]) -> int:
    return db.scalar(select(func.count()).select_from(model)) or 0


def test_login_sends_state_nonce_and_pkce(client: TestClient, google: FakeGoogle) -> None:
    sent = start_login(client, google)
    assert sent["redirect_uri"] == f"{APP_URL}{CALLBACK_PATH}"
    assert sent["scope"] == "openid email profile"
    assert sent["code_challenge_method"] == "S256"
    assert sent["state"] and sent["nonce"]


def test_redirect_uri_ignores_the_host_header(client: TestClient) -> None:
    response = client.get("/api/v1/auth/google/login", headers={"host": "evil.example"})
    assert "evil.example" not in response.headers["location"]


def test_first_sign_in_creates_account_and_default_hub(
    client: TestClient, google: FakeGoogle, db: Session
) -> None:
    google.person("g-1", "Person@Example.com")
    response = sign_in(client, google)
    assert response.status_code == 303
    assert response.headers["location"] == f"{APP_URL}/"
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie

    body = client.get("/api/v1/auth/me").json()
    assert body["user"]["email"] == "person@example.com"
    assert [(h["name"], h["role"], h["plan"]) for h in body["hubs"]] == [
        ("Test Person's Hub", "owner", "pro")
    ]
    assert body["hubs"][0]["trial_ends_at"] is not None
    member = db.scalars(select(HubMember)).one()
    assert member.role is Role.OWNER and member.is_billing_owner
    assert count(db, AuditLog) == 2


def test_only_a_hash_of_the_session_token_is_stored(
    client: TestClient, google: FakeGoogle, db: Session
) -> None:
    google.person("g-1", "a@example.com")
    sign_in(client, google)
    token = client.cookies["attackfold_session"]
    assert db.scalars(select(LoginSession.token_hash)).one() != token


def test_second_sign_in_reuses_the_account_and_rotates_the_session(
    client: TestClient, google: FakeGoogle, db: Session
) -> None:
    google.person("g-1", "a@example.com")
    sign_in(client, google)
    first = client.cookies["attackfold_session"]
    google.person("g-1", "renamed@example.com")
    sign_in(client, google)
    assert client.cookies["attackfold_session"] != first
    assert (count(db, User), count(db, Hub)) == (1, 1)
    assert db.scalars(select(User.email)).one() == "renamed@example.com"
    client.cookies.clear()
    client.cookies.set("attackfold_session", first)
    assert client.get("/api/v1/auth/me").status_code == 401


PICTURE = "https://lh3.googleusercontent.com/a/photo=s96-c"


def test_google_picture_is_saved_and_kept_current(client: TestClient, google: FakeGoogle) -> None:
    google.person("g-1", "a@example.com", picture=PICTURE)
    sign_in(client, google)
    assert client.get("/api/v1/auth/me").json()["user"]["avatar_url"] == PICTURE
    google.person("g-1", "a@example.com")
    sign_in(client, google)
    assert client.get("/api/v1/auth/me").json()["user"]["avatar_url"] is None


@pytest.mark.parametrize(
    "picture",
    [
        "http://lh3.googleusercontent.com/a/x",
        "https://evil.example/x.png",
        "https://googleusercontent.com.evil.example/x",
        "javascript:alert(1)",
        "https://lh3.googleusercontent.com/" + "a" * 2100,
    ],
)
def test_other_picture_addresses_are_dropped(
    client: TestClient, google: FakeGoogle, picture: str
) -> None:
    google.person("g-1", "a@example.com", picture=picture)
    sign_in(client, google)
    assert client.get("/api/v1/auth/me").json()["user"]["avatar_url"] is None


@pytest.mark.parametrize("verified", [False, "false", None])
def test_unverified_email_is_rejected(
    client: TestClient, google: FakeGoogle, db: Session, verified: object
) -> None:
    google.person("g-1", "a@example.com", email_verified=verified)
    response = sign_in(client, google)
    assert response.headers["location"] == f"{APP_URL}/?auth_error=unverified_email"
    assert count(db, User) == 0
    assert client.get("/api/v1/auth/me").status_code == 401


def test_same_email_with_another_google_id_is_refused(
    client: TestClient, google: FakeGoogle, db: Session
) -> None:
    google.person("g-1", "a@example.com")
    sign_in(client, google)
    client.cookies.clear()
    google.person("g-2", "a@example.com")
    assert sign_in(client, google).headers["location"] == FAILED
    assert count(db, User) == 1


def test_a_changed_email_never_takes_over_another_account(
    client: TestClient, google: FakeGoogle, db: Session
) -> None:
    google.person("g-1", "a@example.com")
    sign_in(client, google)
    google.person("g-2", "b@example.com")
    sign_in(client, google)
    google.person("g-2", "a@example.com")
    sign_in(client, google)
    assert client.get("/api/v1/auth/me").json()["user"]["email"] == "b@example.com"
    assert count(db, User) == 2


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "another-app"},
        {"iss": "https://evil.example"},
        {"exp": 1_700_000_100},
        {"nonce": "not-the-one-we-sent"},
    ],
)
def test_bad_id_token_is_rejected(
    client: TestClient, google: FakeGoogle, db: Session, claims: dict[str, object]
) -> None:
    google.person("g-1", "a@example.com", **claims)
    assert sign_in(client, google).headers["location"] == FAILED
    assert count(db, User) == 0


def test_wrong_state_is_rejected(client: TestClient, google: FakeGoogle, db: Session) -> None:
    google.person("g-1", "a@example.com")
    start_login(client, google)
    response = client.get("/api/v1/auth/google/callback?code=x&state=forged")
    assert response.headers["location"] == FAILED
    assert count(db, User) == 0


def test_cancelling_at_google_returns_to_the_app(client: TestClient, google: FakeGoogle) -> None:
    state = start_login(client, google)["state"]
    response = client.get(f"/api/v1/auth/google/callback?error=access_denied&state={state}")
    assert response.headers["location"] == FAILED


def test_access_log_hides_the_callback_query() -> None:
    args = ("127.0.0.1", "GET", f"{CALLBACK_PATH}?code=secret-code", "1.1", 303)
    record = logging.LogRecord("uvicorn.access", 20, "", 0, "%s %s %s %s %s", args, None)
    HideCallbackQuery().filter(record)
    assert "secret-code" not in record.getMessage()
