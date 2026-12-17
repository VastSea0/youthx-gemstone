"""Compare base and guard on independent, already cropped RGB samples."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

from youthx.pair import classify, patch_scores
from youthx.pair_review import PairReview


def evaluate(manifest, session, thresholds):
    counts = {}
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            label = row["label"]
            expected = {"hole": (True, False), "paint": (False, True),
                        "both": (True, True), "clean": (False, False),
                        "object": None, "shadow": (False, False)}[label]
            with Image.open(manifest.parent / row["path"]) as source:
                image = source.convert("RGB")
            frame = SimpleNamespace(pixels=np.asarray(image), surface="fabric", captured=0)
            resized = image.resize((196,196), Image.Resampling.BICUBIC)
            rgb = np.asarray(resized, np.float32).transpose(2,0,1)[None]
            logits = session.run(None, {"rgb":rgb})[0]
            if logits.shape != (14,14,4):
                raise ValueError("Color v2 gerekli")
            base = classify(frame, logits, thresholds, (0,0,*image.size))
            reason = PairReview().check(frame, frame.pixels, logits, patch_scores(logits),
                                        thresholds, base)
            for mode, error in (("base",base.error),("guard",reason)):
                result = counts.setdefault(label, {}).setdefault(mode, Counter())
                result["n"] += 1
                if error:
                    result["review"] += 1
                else:
                    result["exact" if base.flags == expected else "wrong"] += 1
                    result["hole"] += int(base.flags[0])
                    result["paint"] += int(base.flags[1])
    if not counts:
        raise ValueError("Boş değerlendirme listesi")
    return counts


if __name__ == "__main__":
    import onnxruntime as ort
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--root", type=Path, default=Path("runs/dual"))
    args = parser.parse_args()
    net = ort.InferenceSession(str(args.root / "pair-int8.onnx"), providers=["CPUExecutionProvider"])
    limits = json.loads((args.root / "pair.json").read_text())["thresholds"]
    print(json.dumps(evaluate(args.manifest, net, limits), indent=2))
