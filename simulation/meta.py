from pathlib import Path
import hashlib, json, subprocess
from datetime import datetime

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
RUNS.mkdir(exist_ok=True)
MODEL = ROOT.parent / "artifacts/color-v2/pair-int8.onnx"


def metadata():
    hw = ROOT / "hardware.json"
    return dict(
        date=datetime.now().isoformat(),
        hardware=json.loads(hw.read_text("utf-8-sig")) if hw.exists() else {},
        commit=subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
        ).stdout.strip(),
        model="Color v2 INT8",
        sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest()
        if MODEL.exists()
        else None,
        calibration="ESTIMATED • sentetik, saha doğrulaması yok",
    )


if __name__ == "__main__":
    print(json.dumps(metadata()))
