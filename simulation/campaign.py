"""Bounded, resumable local experiments. Never change weights or source code."""

import argparse
import hashlib
import json
import time
from collections import Counter
import cv2 as cv
from auto_scan import ROOT, STORE, GROUPS, run, save, scan_version
from investigate import investigate


def source_id():
    return hashlib.sha256(
        b"".join(
            (ROOT / file).read_bytes()
            for file in (
                "campaign.py",
                "auto_scan.py",
                "investigate.py",
                "surface_scan.py",
                "optics.py",
                "panel.py",
                "evaluation.py",
            )
        )
    ).hexdigest()[:12]


def passes(stats):
    goals = {"clean": 32, "hole": 31, "paint": 31, "spot": 30}
    return (
        all(
            stats["correct"][key][0] >= n and stats["correct"][key][1] == 32
            for key, n in goals.items()
        )
        and not any(k.startswith("paint →") and "Delik" in k for k in stats["errors"])
        and not stats["extra"]
        and not stats["leakedPixels"]
        and stats["coverage"] >= 0.995
    )


def journal(path, history, status):
    lines = [
        "# Otomatik deney dizisi",
        "",
        status,
        "",
        "Her satır 32 bağımsız kurulumda dörder kareyi özetler. Tek kare kararları kullanılır.",
        "",
        "| Tohum | Temiz | Delik | Boya | Nokta | Ek | Zemin pikseli | Hedef |",
        "|---|---|---|---|---|---|---|---|",
    ]
    errors = Counter()
    restored = Counter()
    for row in history:
        stats = row["stats"]
        errors.update(stats["errors"])
        restored.update(row["restored"])
        cells = [f"[{row['seed']}](../{row['folder']}/README.md)"]
        cells.extend(
            str(stats["correct"][k][0]) for k in ("clean", "hole", "paint", "spot")
        )
        cells.extend(
            [
                str(stats["extra"]),
                str(stats["leakedPixels"]),
                "Geçti" if passes(stats) else "Açık",
            ]
        )
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend(
        ["", "## Hata dağılımı", ""] + [f"- {k} · {n}" for k, n in errors.most_common()]
    )
    lines.extend(
        ["", "## Seçilen hatalarda eşleşmeyi geri getiren değişiklikler", ""]
        + [f"- {k} · {n}" for k, n in restored.most_common()]
    )
    save(path / "README.md", "\n".join(lines) + "\n")


def campaign(start, minutes, rounds, stress=False):
    version = source_id()
    profile = "stress" if stress else ""
    path = STORE / f"series-{start}-{profile}{version}"
    path.mkdir(parents=True, exist_ok=True)
    print(path, flush=True)
    deadline = time.monotonic() + minutes * 60
    history = []
    consecutive = 0
    reason = "Tur sayısı tamamlandı."
    for index in range(rounds):
        if source_id() != version:
            reason = "Kod değişti. Yeni sürüm için ayrı dizi başlatın."
            break
        if (path / "STOP").exists() or time.monotonic() >= deadline:
            reason = "Süre veya durdurma isteği nedeniyle durdu."
            break
        entry = path / f"{index:04}.json"
        seed = start + index
        if entry.exists():
            row = json.loads(entry.read_text(encoding="utf8"))
        else:
            journal(path, history, f"Çalışıyor · tohum {seed}")
            stats = run(seed=seed, groups=GROUPS, stress=stress)
            if source_id() != version:
                reason = "Kod değişti. Son tur karşılaştırmaya alınmadı."
                break
            folder = STORE / f"{seed}-{GROUPS}-{profile}{scan_version()}"
            restored = investigate(folder, limit=3)
            row = dict(
                seed=seed, folder=folder.name, stats=stats, restored=dict(restored)
            )
            save(entry, json.dumps(row, ensure_ascii=False, indent=2))
        history.append(row)
        consecutive = consecutive + 1 if passes(row["stats"]) else 0
        if consecutive == 3:
            reason = "Üç ardışık tur hedefte. Önceki deneyler ve kenar kontrolleri ayrıca doğrulanmalı."
            break
    journal(path, history, reason)
    print(reason, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=int(time.time()))
    parser.add_argument("--minutes", type=int, default=30)
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--stress", action="store_true")
    args = parser.parse_args()
    if min(args.start, args.minutes, args.rounds) < 1:
        parser.error("Pozitif değer gerekli")
    cv.setNumThreads(2)
    campaign(args.start, args.minutes, args.rounds, args.stress)
