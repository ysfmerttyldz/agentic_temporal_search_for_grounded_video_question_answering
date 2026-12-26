"""Side comparison from the stored clip scores of a scan run, without the GPU (see src/eval/adaptive.py).

    python scripts/replay_adaptive.py results/runs/<scan run>
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.eval.adaptive import VARIANTS, replay  # noqa: E402
from src.eval.metrics import evaluate, paired_difference  # noqa: E402
from src.runner import read_jsonl  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run", type=Path)
    a = p.parse_args()
    scan = read_jsonl(a.run / "preds.jsonl")
    traces = {r["qid"]: r["trace"] for r in read_jsonl(a.run / "traces.jsonl")}
    c = yaml.safe_load((a.run / "config.yaml").read_text(encoding="utf-8"))["scan"]
    runs = {"scan agent (as run)": scan,
            **{name: [{**r, **replay(traces[r["qid"]], c, v)} for r in scan] for name, v in VARIANTS.items()}}
    for name, rows in runs.items():
        m = evaluate(rows)
        print(f"{name:22s} n {len(rows)}  Acc {m['Acc']:.1f}  Acc@GQA {m['Acc@GQA']:.1f}  "
              f"Acc@GQA_IoU {m['Acc@GQA_IoU']:.1f}  images {sum(r['images'] for r in rows) / len(rows):.1f}")
    print(f"adaptive_96 looks at every clip in {sum(r['all_clips'] for r in runs['adaptive_96'])} questions")
    print("\nadaptive_96 minus ...   Acc@GQA [95 % interval over videos]")
    for name, rows in runs.items():
        if name != "adaptive_96":
            print(f"{name:22s} {'%+.1f [%+.1f, %+.1f]' % paired_difference(runs['adaptive_96'], rows, 'Acc@GQA')}")


if __name__ == "__main__":
    main()
