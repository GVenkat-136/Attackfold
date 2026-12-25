"""The App token is signed with the private key, and a repository token stays out of sight."""

from pathlib import Path

import pytest
from joserfc import jwt
from joserfc.jwk import RSAKey

from workers.integrations import github
from workers.sandbox import docker
from workers.settings import WorkerSettings


def test_the_app_token_is_short_lived_and_signed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = RSAKey.generate_key(2048)
    (tmp_path / "app.pem").write_bytes(key.as_pem(private=True))
    settings = WorkerSettings(
        github_app_id="42", github_app_private_key_file=str(tmp_path / "app.pem")
    )
    monkeypatch.setattr(github, "get_settings", lambda: settings)
    claims = jwt.decode(github._app_token(), key).claims
    assert claims["iss"] == "42" and claims["exp"] - claims["iat"] <= 600


def test_a_missing_key_is_said_plainly(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = WorkerSettings(github_app_id="42", github_app_private_key_file="/nowhere.pem")
    monkeypatch.setattr(github, "get_settings", lambda: settings)
    with pytest.raises(docker.SandboxError, match="cannot be read"):
        github._app_token()


def test_the_token_goes_through_the_pipe_not_the_command_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, object] = {}

    def run(name: str, timeout: int, *args: str, stdin: bytes | None = None) -> tuple[int, bytes]:
        seen["args"], seen["stdin"] = args, stdin
        return 0, b"{}"

    monkeypatch.setattr(docker, "_run", run)
    docker._fetch("x", "net", [], "s3cret-token", "versions", "https://github.com/a/b.git")
    assert seen["stdin"] == b"s3cret-token\n"
    assert not any("s3cret-token" in part for part in seen["args"])  # type: ignore[attr-defined]
