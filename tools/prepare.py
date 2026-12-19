"""Verify the handoff and, optionally, install the live model in a fresh team tree."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from threading import Event
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "artifacts"
TEAM = ROOT / "youthx-gemstone/takimlar/youthx"


def digest(path):
    with path.open("rb") as stream:
        sha = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1048576), b""):
            sha.update(chunk)
        return sha.hexdigest()


def verify():
    for line in (ASSETS / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split(None, 1)
        if digest(ASSETS / name) != expected:
            raise SystemExit(f"Dosya doğrulanamadı: {name}")
    print("Model ve raporların SHA-256 değerleri doğru.")


def install():
    mapping = {
        "dual/pair.json": "color-v2/pair.json",
        "dual/pair-int8.onnx": "color-v2/pair-int8.onnx",
        "operator-roi.json": "operator-roi.json",
        "stop-v2/edge.npz": "stop-v2/edge.npz",
    }
    todo = []
    for target, source in mapping.items():
        path, src = TEAM / "runs" / target, ASSETS / source
        if path.exists() or path.is_symlink():
            if not path.is_file() or digest(path) != digest(src):
                raise SystemExit(f"Mevcut dosya farklı, üzerine yazılmadı: {path}")
        else:
            todo.append((path, src))
    for path, src in todo:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as dest, src.open("rb") as source:
            shutil.copyfileobj(source, dest)
    print(f"Canlı model hazır. Yeni dosya sayısı {len(todo)}.")


def smoke():
    import numpy as np
    sys.path.insert(0, str(TEAM / "src"))
    from youthx.pair import PairDetector
    roi = tuple(json.loads((ASSETS / "operator-roi.json").read_text()))
    detector = PairDetector(ASSETS / "color-v2", SimpleNamespace(roi=roi), Event())
    if detector.net.get_outputs()[0].shape != [14, 14, 4]:
        raise SystemExit("Beklenmeyen model boyutu")
    frame = SimpleNamespace(surface="fabric", pixels=np.full((180, 320, 3), 180, np.uint8))
    decision = detector.predict(frame)
    if decision.error or len(decision.scores) != 2 or not np.isfinite(decision.scores).all():
        raise SystemExit(decision.error or "Model iki geçerli sonuç üretmedi")
    print("Kamera kullanmadan ONNX çıkarımı tamamlandı. Bu bir doğruluk testi değildir.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    verify()
    if args.smoke:
        smoke()
    if args.install:
        install()
