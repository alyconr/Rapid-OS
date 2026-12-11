"""A small HTTP service with the standard library: a greeting and a health route."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


def route(path: str) -> tuple[int, dict[str, str]]:
    """Status code and JSON body for a GET request to `path`."""
    url = urlparse(path)
    if url.path == "/health":
        return 200, {"status": "ok"}
    if url.path == "/hello":
        name = parse_qs(url.query).get("name", ["world"])[0].strip() or "world"
        return 200, {"message": f"Hello, {name}!"}
    return 404, {"error": "not found"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 (the name is the http.server API)
        status, body = route(self.path)
        payload = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Listening on port {port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
