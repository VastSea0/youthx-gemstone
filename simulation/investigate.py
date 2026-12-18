"""Probe a reproducible failure by changing one acquisition factor per trial."""

import argparse
from collections import Counter
import json
from pathlib import Path
import cv2 as cv
from auto_scan import STORE, evaluate, save


def changes(case):
    for name, value in [
        ("jpeg", 100),
        ("noise", 0),
        ("wb", 1),
        ("shadow", 0),
        ("light", 1),
        ("focus", case["p"]["height"]),
    ]:
        if case["p"].get(name) != value:
            yield f"{name}={value}", dict(case, p=dict(case["p"], **{name: value}))
    if case["p"].get("gamma", 1) != 1:
        yield "gamma=1", dict(case, p=dict(case["p"], gamma=1))
    if case["p"].get("dead"):
        yield "dead=0", dict(case, p=dict(case["p"], dead=False))
    if case["v"]:
        yield "v=0", dict(case, v=0)
    if case["kind"] in ("hole", "paint"):
        enabled = not case.get("panel", False)
        yield f"panel={int(enabled)}", dict(case, panel=enabled)


def good(row):
    return row["correct"] and not row["fp"] and not row["leak"]


def probe(row):
    case = {
        k: row[k] for k in ("p", "defects", "v", "seed", "kind", "panel") if k in row
    }
    now = evaluate(case)
    result = dict(
        case=case,
        previous=row["label"],
        current=now["label"],
        resolved=good(now),
        trials={},
    )
    if not good(now):
        for name, trial in changes(case):
            r = evaluate(trial)
            result["trials"][name] = dict(
                label=r["label"], ok=good(r), extra=r["fp"], leak=r["leak"]
            )
    return result


def investigate(folder, limit=20):
    rows = []
    for source in sorted(folder.glob("[0-9]*.json")):
        rows.extend(
            r for r in json.loads(source.read_text(encoding="utf8")) if not good(r)
        )
    results = []
    restored = Counter()
    for row in rows[:limit]:
        result = probe(row)
        results.append(result)
        restored.update(k for k, v in result["trials"].items() if v["ok"])
        save(folder / "probes.json", json.dumps(results, ensure_ascii=False, indent=2))
    lines = [
        "# Tek değişkenli kontroller",
        "",
        f"{len(rows)} sorunlu sahneden {len(results)} tanesi güncel kodla tekrar çalıştırıldı. Bu karşılaştırmalar olası etkenleri gösterir. Birden fazla etken aynı sahneyi düzeltebilir.",
        "",
        "| Tohum | Tür | Kayıt | Güncel | Eşleşmeyi sağlayan değişiklikler |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        solved = ", ".join(k for k, v in r["trials"].items() if v["ok"])
        case = r["case"]
        lines.append(
            f"| {case['seed']} | {case['kind']} | {r['previous']} | {r['current']} | {'Güncel kodda düzeldi' if r['resolved'] else solved or 'Tek değişiklik yeterli olmadı'} |"
        )
    save(folder / "probes.md", "\n".join(lines) + "\n")
    return restored


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path, help="runs/auto altındaki deney klasörü")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    folder = args.run.resolve()
    if (
        folder.parent != STORE.resolve()
        or not (folder / "complete.json").is_file()
        or args.limit < 1
    ):
        parser.error("Tamamlanmış bir otomatik tarama ve pozitif sınır gerekli")
    cv.setNumThreads(3)
    print(investigate(folder, args.limit))
