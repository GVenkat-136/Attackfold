"""The ownership check must never reach a private or internal address."""

import socket

import pytest

from shared.db import VerificationMethod
from workers.ownership import check, public_http


@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.0.0.5",
        "172.16.1.1",
        "192.168.1.1",
        "169.254.169.254",
        "100.64.0.1",
        "0.0.0.0",
        "224.0.0.1",
        "168.63.129.16",
        "::1",
        "fe80::1",
        "fd00::1",
        "::ffff:127.0.0.1",
        "64:ff9b::a00:1",
        "2002:7f00:1::",
        "fec0::1",
    ],
)
def test_internal_addresses_are_not_public(address: str) -> None:
    assert not public_http.is_public(address)


def test_ordinary_addresses_are_public() -> None:
    assert public_http.is_public("93.184.215.14")
    assert public_http.is_public("2606:2800:21f:cb07:6820:80da:af6b:8b2c")


def answers(*addresses: str):  # type: ignore[no-untyped-def]
    return lambda *args, **kwargs: [(None, None, None, "", (address, 443)) for address in addresses]


def test_one_private_address_refuses_the_whole_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", answers("93.184.215.14", "127.0.0.1"))
    with pytest.raises(public_http.FetchError):
        public_http.public_addresses("sneaky.example.com")


def test_no_connection_is_made_to_a_private_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", answers("10.0.0.1"))

    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("connected to a private address")

    monkeypatch.setattr(socket, "create_connection", forbidden)
    with pytest.raises(public_http.FetchError):
        public_http.fetch_text("internal.example.com", "/x")


def test_the_connection_goes_to_the_checked_address(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", answers("93.184.215.14"))
    seen: list[object] = []

    def refuse(address: object, *args: object) -> None:
        seen.append(address)
        raise OSError

    monkeypatch.setattr(socket, "create_connection", refuse)
    with pytest.raises(public_http.FetchError):
        public_http.fetch_text("shop.example.com", "/x")
    assert seen == [("93.184.215.14", 443)]


@pytest.mark.parametrize(
    ("found", "expected"),
    [
        (["attackfold-verification=abc"], None),
        (["v=spf1", "attackfold-verification=abc"], None),
        (["attackfold-verification=other"], check.MISMATCH),
        ([], check.DNS_NOT_FOUND),
    ],
)
def test_dns_proof(monkeypatch: pytest.MonkeyPatch, found: list[str], expected: str | None) -> None:
    monkeypatch.setattr(check, "txt_records", lambda name: found)
    assert check.check_ownership(VerificationMethod.DNS, "example.com", "abc") == expected


def test_file_proof(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(check, "fetch_text", lambda host, path: "attackfold-verification=abc\n")
    assert check.check_ownership(VerificationMethod.FILE, "example.com", "abc") is None
    monkeypatch.setattr(check, "fetch_text", lambda host, path: "<html>hello</html>")
    assert check.check_ownership(VerificationMethod.FILE, "example.com", "abc") == check.MISMATCH
