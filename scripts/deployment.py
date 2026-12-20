"""Deterministic ZIPs from a fixed manifest. No repository-wide file discovery."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def report(path):
    content = path.read_bytes()
    print(f"{path}  {len(content)} bytes  SHA-256 {sha256(content).hexdigest()}")


def archive(target, files):
    target.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(target, "w") as output:
        for name, content in sorted(files.items()):
            # Fixed date, Unix regular file, world-readable, no host-specific paths.
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            output.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(target) as check:
        if check.testzip() or sorted(files) != check.namelist():
            raise ValueError("Invalid deployment archive")
    report(target)
