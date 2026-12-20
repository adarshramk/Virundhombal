"""Package static assets with a staged config. Never edit the checkout."""

import argparse
import json
import re
from urllib.parse import urlsplit

from deployment import DIST, ROOT, archive

MODULES = [
    "app",
    "art",
    "common",
    "cloud",
    "editor",
    "live",
    "modes",
    "notifications",
    "plan",
    "storage",
    "time",
]
FILES = ["index.html", "style.css", "auth.json", *(f"js/{m}.js" for m in MODULES)]
TARGET = DIST / "virundhombal-frontend.zip"


def production_base(value):
    url = urlsplit(value)
    host = url.hostname or ""
    if (
        not re.fullmatch(r"https://[A-Za-z0-9.-]+/api/v1/?", value)
        or "." not in host
        or host.endswith((".localhost", ".local", ".invalid", ".test", ".example"))
        or not host.split(".")[-1].isalpha()
        or any(
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
            for label in host.split(".")
        )
    ):
        raise ValueError("Supply the public HTTPS API base ending in /api/v1")
    return value.rstrip("/")


def build(base=None):
    files = {name: (ROOT / "frontend" / name).read_bytes() for name in FILES}
    if base is None:
        print("PREVIEW ONLY: same-origin API. Rebuild with --api-base for Amplify.")
        base = "/api/v1"
    else:
        base = production_base(base)
    files["config.js"] = f"export const apiBase = {json.dumps(base)};\n".encode()
    archive(TARGET, files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--api-base", type=production_base)
    group.add_argument(
        "--preview", action="store_true", help="Build a same-origin test ZIP"
    )
    build(parser.parse_args().api_base)
