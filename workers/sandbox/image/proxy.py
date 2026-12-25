"""A tiny CONNECT proxy that reaches listed hosts on port 443, and nothing else."""

import ipaddress
import os
import select
import socket
import socketserver

ALLOWED = frozenset(os.environ["ALLOWED_HOSTS"].split(","))


def public_address(host: str) -> str:
    addresses = [str(e[4][0]) for e in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
    if not addresses or not all(ipaddress.ip_address(a).is_global for a in addresses):
        raise OSError("not a public address")
    return addresses[0]


class Handler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        client = self.request
        client.settimeout(30)
        head = b""
        while b"\r\n\r\n" not in head and len(head) < 8192:
            data = client.recv(1024)
            if not data:
                return
            head += data
        parts = head.split(b"\r\n", 1)[0].decode("latin-1").split()
        host, _, port = parts[1].partition(":") if len(parts) == 3 else ("", "", "")
        if not parts or parts[0] != "CONNECT" or port != "443" or host not in ALLOWED:
            client.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
            return
        try:
            upstream = socket.create_connection((public_address(host), 443), timeout=30)
        except OSError:
            client.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
            return
        with upstream:
            client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            pair = {client: upstream, upstream: client}
            while True:
                ready, _, _ = select.select(list(pair), [], [], 60)
                if not ready:
                    return
                for source in ready:
                    data = source.recv(65536)
                    if not data:
                        return
                    pair[source].sendall(data)


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    Server(("0.0.0.0", 8080), Handler).serve_forever()
