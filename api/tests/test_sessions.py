from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import LoginSession
from conftest import APP_URL, FakeGoogle, sign_in

ME = "/api/v1/auth/me"
ORIGIN = {"origin": APP_URL}


def signed_in(client: TestClient, google: FakeGoogle) -> str:
    google.person("g-1", "a@example.com")
    sign_in(client, google)
    return client.cookies["attackfold_session"]


def use(client: TestClient, token: str) -> None:
    client.cookies.clear()
    client.cookies.set("attackfold_session", token)


def test_me_needs_a_session(client: TestClient) -> None:
    assert client.get(ME).status_code == 401
    use(client, "made-up-token")
    assert client.get(ME).status_code == 401


def test_idle_session_expires(client: TestClient, google: FakeGoogle, db: Session) -> None:
    signed_in(client, google)
    stale = datetime.now(UTC) - timedelta(hours=24, minutes=1)
    db.execute(update(LoginSession).values(last_seen_at=stale))
    db.commit()
    assert client.get(ME).status_code == 401


def test_session_expires_after_the_maximum_lifetime(
    client: TestClient, google: FakeGoogle, db: Session
) -> None:
    signed_in(client, google)
    db.execute(update(LoginSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    db.commit()
    assert client.get(ME).status_code == 401


def test_sign_out_ends_only_this_session(client: TestClient, google: FakeGoogle) -> None:
    first = signed_in(client, google)
    client.cookies.clear()
    second = signed_in(client, google)
    assert client.post("/api/v1/auth/logout", headers=ORIGIN).status_code == 204
    use(client, second)
    assert client.get(ME).status_code == 401
    use(client, first)
    assert client.get(ME).status_code == 200


def test_sign_out_everywhere(client: TestClient, google: FakeGoogle) -> None:
    first = signed_in(client, google)
    client.cookies.clear()
    signed_in(client, google)
    assert client.post("/api/v1/auth/logout-all", headers=ORIGIN).status_code == 204
    use(client, first)
    assert client.get(ME).status_code == 401


def test_sign_out_from_another_site_is_refused(client: TestClient, google: FakeGoogle) -> None:
    signed_in(client, google)
    for path in ("/api/v1/auth/logout", "/api/v1/auth/logout-all"):
        assert client.post(path, headers={"origin": "https://evil.example"}).status_code == 403
        assert client.post(path).status_code == 403
    assert client.get(ME).status_code == 200
