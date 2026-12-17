"""Verify tracked assets with Windows checkout line endings, without installing."""

import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import prepare


def verify():
    normalized = 0
    for line in (prepare.ASSETS / "SHA256SUMS").read_text("utf-8").splitlines():
        expected, name = line.split(None, 1)
        path = prepare.ASSETS / name
        if prepare.digest(path) == expected:
            continue
        if path.suffix in {".json", ".csv"}:
            raw = path.read_bytes()
            if hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == expected:
                normalized += 1
                continue
        raise SystemExit(f"SHA-256 uyuşmazlığı • {name}")
    print(
        f"SHA-256 doğrulandı. CRLF satır sonları düzeltilerek okunan metin sayısı {normalized}."
    )
    prepare.smoke()


if __name__ == "__main__":
    verify()
