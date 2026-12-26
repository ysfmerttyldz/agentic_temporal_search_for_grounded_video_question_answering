"""One row per finished run: metrics with each method's own spans, and with every span set to 5 seconds.

    python scripts/summarize_runs.py results/runs/<run> [<run> ...] --out results/summary.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402

from src.agent.scan import window  # noqa: E402
from src.config import ROOT, data_root, load_config  # noqa: E402
from src.data.samples import load_samples  # noqa: E402
from src.eval.metrics import evaluate  # noqa: E402
from src.runner import read_jsonl  # noqa: E402

METRICS = ["Acc", "Acc@GQA", "Acc@GQA_IoU", "mIoP", "mIoU"]


def duration(path: str) -> float:
    video = cv2.VideoCapture(str(path))
    seconds = video.get(cv2.CAP_PROP_FRAME_COUNT) / video.get(cv2.CAP_PROP_FPS)
    video.release()
    return seconds


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("runs", nargs="+", type=Path)
    p.add_argument("--seconds", type=float, default=5.0)
    p.add_argument("--out", type=Path, default=ROOT / "results" / "summary.csv")
    a = p.parse_args()
    root, videos, lengths, table = data_root(load_config()), {}, {}, []
    for split in ("val", "test"):
        videos.update({s.qid: s.video_path for s in load_samples("nextgqa", root, split)})
    for run in a.runs:
        rows, stored = read_jsonl(run / "preds.jsonl"), json.loads((run / "metrics.json").read_text(encoding="utf-8"))
        same = []
        for r in rows:
            path = videos[r["qid"]]
            d = lengths[path] = lengths.get(path) or duration(path)
            span = r["pred_segment"]  # no span = middle of the video
            same.append({**r, "pred_segment": window(sum(span) / 2 if span else d / 2, a.seconds, d)})
        own, fixed = evaluate(rows), evaluate(same)
        table.append({"run": run.name, "questions": len(rows), **{m: round(own[m], 1) for m in METRICS},
                      **{f"{m} ({a.seconds:g} s)": round(fixed[m], 1) for m in METRICS[1:]},
                      "images": round(stored["avg_images"], 1), "seconds": round(stored["avg_total_seconds"], 1)})
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, table[0])
        w.writeheader()
        w.writerows(table)
    print(a.out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
