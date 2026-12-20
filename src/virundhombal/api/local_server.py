"""Development only. Bind to loopback without request logging."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..services.recipes import MAX_BODY, Problem
from .router import route

ROOT = Path(__file__).resolve().parents[3] / "frontend"
ASSETS = {
    "/": "index.html",
    "/index.html": "index.html",
    "/style.css": "style.css",
    "/config.js": "config.js",
    "/auth.json": "auth.json",
    **{
        f"/js/{name}.js": f"js/{name}.js"
        for name in (
            "app",
            "art",
            "common",
            "cloud",
            "editor",
            "plan",
            "live",
            "storage",
            "time",
            "modes",
            "notifications",
        )
    },
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def dispatch(self):
        path = self.path.partition("?")[0]
        if self.command in ("GET", "HEAD") and path in ASSETS:
            asset = (ROOT / ASSETS[path]).resolve()
            if asset.is_relative_to(ROOT) and asset.is_file():
                content = asset.read_bytes()
                self.send_response(200)
                mime = {
                    ".js": "text/javascript",
                    ".json": "application/json",
                    ".html": "text/html",
                    ".css": "text/css",
                }[asset.suffix]
                self.send_header("Content-Type", mime + "; charset=utf-8")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(content)
                return
        self.connection.settimeout(10)
        error = None
        body = b""
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if (
                length < 0
                or "Transfer-Encoding" in self.headers
                or len(self.headers.get_all("Content-Length", [])) > 1
            ):
                raise ValueError
            if length > MAX_BODY:
                error = Problem(413, "TOO_LARGE", "Request exceeds byte limit")
            elif length:
                body = self.rfile.read(length)
                if len(body) != length:
                    raise ValueError
        except (ValueError, TimeoutError):
            error = Problem(400, "INVALID_BODY", "Invalid request body")
        status, headers, out = route(
            self.command, self.path, self.headers, body, problem=error
        )
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(out)

    do_GET = do_POST = do_OPTIONS = do_PUT = do_DELETE = do_PATCH = do_HEAD = (
        do_TRACE
    ) = do_CONNECT = dispatch


def server(port=8000):
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    with server(parser.parse_args().port) as http:
        print(f"Virundhombal http://127.0.0.1:{http.server_port}", flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
