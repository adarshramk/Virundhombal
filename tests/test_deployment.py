"""Build only into temporary output directories. No endpoint is contacted."""

import json
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def test_artifacts(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import build_frontend
    import build_lambda
    import verify_packages

    monkeypatch.setattr(build_lambda, "DIST", tmp_path)
    monkeypatch.setattr(verify_packages, "DIST", tmp_path)
    for module in (build_lambda, build_frontend):
        monkeypatch.setattr(module, "TARGET", tmp_path / module.TARGET.name)
    config = SCRIPTS.parent / "frontend" / "config.js"
    original = config.read_bytes()
    assert b'"/api/v1"' in original
    # IANA reserved domain only exercises string substitution.
    base = "https://api.example.org/api/v1"
    build_lambda.build()
    build_frontend.build(base + "/")
    verify_packages.verify_frontend()
    with ZipFile(build_frontend.TARGET) as z:
        assert (
            z.read("config.js").decode()
            == f"export const apiBase = {json.dumps(base)};\n"
        )
    before = [mod.TARGET.read_bytes() for mod in (build_lambda, build_frontend)]
    build_lambda.build()
    build_frontend.build(base)
    assert before == [mod.TARGET.read_bytes() for mod in (build_lambda, build_frontend)]
    assert original == config.read_bytes()
    assert sys.version_info[:2] == (3, 12)
    verify_packages.verify_lambda()


@pytest.mark.parametrize(
    "base",
    [
        "/api/v1",
        "https://localhost/api/v1",
        "https://127.0.0.1/api/v1",
        "http://api.example.org/api/v1",
        "https://api.example.org",
        "https://api.example.org/api/v1?key=value",
        "https://user@api.example.org/api/v1",
    ],
)
def test_reject_wrong_production_url(base, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import build_frontend

    with pytest.raises(ValueError):
        build_frontend.production_base(base)
