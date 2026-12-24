"""Fetches one small file from a user's host without letting them reach ours.

The name is resolved once, every address must be public, and the connection goes
to the address that was checked. Redirects are never followed.
"""

import contextlib
import http.client
import ipaddress
import socket
import ssl
import threading

TIMEOUT_SECONDS = 5.0
# For the whole request. A server sending one byte at a time cannot go past it.
DEADLINE_SECONDS = 8.0
MAX_BYTES = 4096
# Addresses that look public but lead inside a network or to a cloud's own service.
BLOCKED_NETWORKS = tuple(
    ipaddress.ip_network(network)
    for network in ("64:ff9b::/96", "2002::/16", "2001::/32", "fec0::/10", "168.63.129.16/32")
)


class FetchError(Exception):
    pass


def is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if not ip.is_global or ip.is_multicast or ip.is_reserved:
        return False
    return not any(ip.version == net.version and ip in net for net in BLOCKED_NETWORKS)


def public_addresses(host: str) -> list[str]:
    try:
        found = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as error:
        raise FetchError from error
    addresses = [str(entry[4][0]) for entry in found]
    # One private address is enough to refuse the whole name.
    if not addresses or not all(is_public(address) for address in addresses):
        raise FetchError
    return addresses


class PinnedConnection(http.client.HTTPSConnection):
    """Connects to a given address while checking the certificate for the host name."""

    def __init__(self, host: str, address: str) -> None:
        self.tls = ssl.create_default_context()
        super().__init__(host, 443, timeout=TIMEOUT_SECONDS, context=self.tls)
        self.address = address

    def abort(self) -> None:
        if self.sock is not None:
            with contextlib.suppress(OSError):
                self.sock.shutdown(socket.SHUT_RDWR)

    def connect(self) -> None:
        raw = socket.create_connection((self.address, self.port), self.timeout)
        self.sock = self.tls.wrap_socket(raw, server_hostname=self.host)


def fetch_text(host: str, path: str) -> str:
    connection = PinnedConnection(host, public_addresses(host)[0])
    deadline = threading.Timer(DEADLINE_SECONDS, connection.abort)
    deadline.start()
    try:
        connection.request("GET", path, headers={"user-agent": "Attackfold-Verification"})
        response = connection.getresponse()
        if response.status != 200:
            raise FetchError
        return response.read(MAX_BYTES).decode("utf-8", errors="replace")
    except (OSError, http.client.HTTPException) as error:
        raise FetchError from error
    finally:
        deadline.cancel()
        connection.close()
