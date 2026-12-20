"""Offline deployment checks. Run after both builds with Python 3.12."""

import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

import build_frontend
import build_lambda
from deployment import DIST, ROOT


def verify_frontend():
    with ZipFile(build_frontend.TARGET) as z:
        names = set(z.namelist())
        assert names == {*build_frontend.FILES, "config.js"}
        config = z.read("config.js").decode()
        base = json.loads(
            config.removeprefix("export const apiBase = ").removesuffix(";\n")
        )
        if base != "/api/v1":
            assert base == build_frontend.production_base(base)
        for name in build_frontend.FILES:
            raw = z.read(name)
            assert raw == (ROOT / "frontend" / name).read_bytes()
            source = raw.decode()
            if name == "index.html":
                links = re.findall(r'(?:href|src)="(\.[^"]+)"', source)
                assert "./style.css" in links and "./js/app.js" in links
            else:
                links = re.findall(r'from "(\.[^"]+)"', source)
            for link in links:
                assert (
                    posixpath.normpath(posixpath.join(posixpath.dirname(name), link))
                    in names
                )
        print(f"Frontend: {len(names)} root-relative assets, API base {base}")


def verify_lambda():
    fixtures = {
        k: json.loads((DIST / f"{k}-event.json").read_text(encoding="utf-8"))
        for k in ("health", "recipes", "plan")
    }
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        assert not folder.is_relative_to(ROOT)
        with ZipFile(build_lambda.TARGET) as z:
            expected = {f"virundhombal/{m}.py" for m in build_lambda.MODULES}
            expected.update(
                f"virundhombal/data/recipes/{r}.json" for r in build_lambda.RECIPES
            )
            assert sorted(expected) == sorted(z.namelist())
            assert all(i.external_attr >> 16 == 0o100644 for i in z.infolist())
            z.extractall(folder)
        # The child receives only test code and JSON, never project import paths.
        probe = Path(__file__).with_name("lambda_probe.py").read_text(encoding="utf-8")
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
        subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-X", "utf8", "-c", probe],
            input=json.dumps(fixtures).encode(),
            cwd=folder,
            env=env,
            check=True,
            timeout=60,
        )
        assert not list(folder.rglob("__pycache__"))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    verify_frontend()
    verify_lambda()
