"""Compare ways to pick the evidence, on the candidate spans that a finished agent run already collected.

    python scripts/compare_judges.py results/runs/<agent run> results/runs/<other agent run>

Only the last step of the agent is repeated, so this is much cheaper than running the agent once per judge.
Choose the judge on val, then set `agent.judge` in configs/default.yaml.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tqdm.auto import tqdm  # noqa: E402

from src.agent.loop import TemporalSearchAgent  # noqa: E402
from src.config import ROOT, load_config  # noqa: E402
from src.eval.metrics import evaluate, paired_difference  # noqa: E402
from src.models.vlm import Meter, build_vlm, reset_peak_memory  # noqa: E402
from src.runner import read_jsonl, select_samples  # noqa: E402
from src.video.frames import Video  # noqa: E402

JUDGES = ["padded", "inside", "choose", "grouped"]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("runs", nargs="+", type=Path)
    p.add_argument("--limit", type=int)
    p.add_argument("--backend", choices=["qwen", "mock"])
    a = p.parse_args()
    cfg = load_config()
    if a.backend:
        cfg["model"]["backend"] = a.backend
    samples = {s.qid: s for s in select_samples(cfg)}
    vlm = Meter(build_vlm(cfg))
    folder = ROOT / "results" / "judges"
    folder.mkdir(parents=True, exist_ok=True)

    for run in a.runs:
        preds = {r["qid"]: r for r in read_jsonl(run / "preds.jsonl")}
        traces = {r["qid"]: r["trace"] for r in read_jsonl(run / "traces.jsonl")}
        out = folder / f"{cfg['model']['backend']}_{run.name}.jsonl"
        done = {r["qid"]: r["scores"] for r in read_jsonl(out)}
        records = {j: [] for j in JUDGES}
        with open(out, "a", encoding="utf-8") as f:
            for qid in tqdm(list(preds)[:a.limit], desc=run.name):
                pred, trace = preds[qid], traces[qid]
                ground = [x for x in trace if x["step"] == "ground"]
                spans = [c for c, _ in ast.literal_eval(ground[0]["raw"])] if ground else []
                if spans and qid not in done:
                    reset_peak_memory()
                    with Video(samples[qid].video_path, cfg["model"]["frame_size"]) as video:
                        agent = TemporalSearchAgent(samples[qid], video, vlm, None, cfg)
                        agent.seen = {t: video.frame(t) for x in trace if x["step"] != "verify" for t in x.get("times", [])}
                        done[qid] = {}
                        for j in JUDGES:
                            agent.cfg = {**cfg["agent"], "judge": j}
                            done[qid][j] = agent.judge(pred["prediction"], spans)
                    f.write(json.dumps({"qid": qid, "spans": spans, "scores": done[qid]}) + "\n")
                    f.flush()
                for j in JUDGES:
                    best = spans[max(range(len(spans)), key=done[qid][j].__getitem__)] if spans else pred["pred_segment"]
                    records[j].append({**pred, "pred_segment": best})
        print(f"\n{run.name}: {len(records['padded'])} questions")
        for j in JUDGES:
            m = evaluate(records[j])
            line = f"  {j:8s}" + "".join(f" {k} {m[k]:5.1f}" for k in ("Acc@GQA", "Acc@GQA_IoU", "mIoP", "IoP@0.5", "mIoU"))
            if j != "padded":
                for k in ("Acc@GQA", "Acc@GQA_IoU"):
                    d, low, high = paired_difference(records[j], records["padded"], k)
                    line += f" | {k} {d:+.1f} [{low:+.1f}, {high:+.1f}]"
            print(line)


if __name__ == "__main__":
    main()
