# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic source-only publisher. No recursive file collection."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile, ZipInfo
import re

ROOT = Path(__file__).resolve().parent
NAME = "Longshot-Duo-0.1.0-preview.2"
FILES = ("CHANGELOG.md", "COPYING", "EVIDENCE.md", "NOTICE.txt", "README.md",
         "duo.py", "longshot-duo.patch", "repack.py")
BASELINE = {
    "COPYING": "3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986",
    "longshot-duo.patch": "1cac8f9f0a07a119e226790900d9e78d76439aaaaedc85d554bc1e8f8faeaa96",
}


def digest(data):
    return sha256(data).hexdigest()


def release():
    items = {}
    for name in FILES:
        path = ROOT / name
        if not path.is_file() or path.is_symlink() or path.resolve().parent != ROOT:
            raise ValueError(name)
        data = path.read_bytes()
        text = data.decode("utf8")
        if name in BASELINE and digest(data) != BASELINE[name]:
            raise ValueError("Unexpected source: " + name)
        if "\x00" in text or re.search(r"(?i)(?:[a-z]:\\|(?<!\w)[a-z]:/(?!/)|-----BEGIN [A-Z ]*PRIVATE KEY-----|ssh-(?:rsa|ed25519) [A-Za-z0-9+/]+|GIT binary [p]atch)", text):
            raise ValueError("Check sensitive data: " + name)
        items[name] = data
    items["SHA256SUMS"] = "".join(f"{digest(v)}  {k}\n" for k, v in items.items()).encode("ascii")
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, data in items.items():
            member = ZipInfo(NAME + "/" + name, (2026, 12, 26, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, data)
    raw = buf.getvalue()
    path = ROOT.parent / (NAME + ".zip")
    for target, data in [(ROOT / "SHA256SUMS", items["SHA256SUMS"]), (path, raw),
                         (path.with_suffix(".zip.sha256"), f"{digest(raw)}  {path.name}\n".encode("ascii"))]:
        if target.exists() and target.read_bytes() == data:
            continue
        with target.open("xb") as f:
            f.write(data)
    print(digest(raw), path.name)


if __name__ == "__main__":
    release()
