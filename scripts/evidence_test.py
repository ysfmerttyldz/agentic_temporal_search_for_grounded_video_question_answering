"""Evidence test: answer again from the shown evidence only, and from the video without it.

    python scripts/evidence_test.py --runs baseline agent_no_planner scan --n 200 --holdout-from 100 --limit 100

--runs names finished runs on the same questions. Answers are stored one by one, so the script can be stopped,
and naming one more run later only adds the missing answers.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tqdm.auto import tqdm  # noqa: E402

from src.config import ROOT, load_config  # noqa: E402
from src.data.samples import LETTERS  # noqa: E402
from src.eval.evidence import PROMPT, outside, random_window, spread, window  # noqa: E402
from src.eval.metrics import paired_difference  # noqa: E402
from src.models.vlm import build_vlm  # noqa: E402
from src.prediction import with_timestamps  # noqa: E402
from src.runner import read_jsonl, select_samples  # noqa: E402
from src.video.frames import Video  # noqa: E402


def find_run(name: str, cfg: dict, qids: set[str]) -> dict[str, dict]:
    """Predictions of the newest finished run with this name on exactly these questions."""
    d = cfg["data"]
    pattern = "_".join([cfg["model"]["backend"], d["dataset"], d["split"], name, "[0-9a-f]" * 8])
    folders = sorted((ROOT / "results" / "runs").glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    for folder in folders:
        rows = {r["qid"]: r for r in read_jsonl(folder / "preds.jsonl")}
        if set(rows) == qids:
            print(f"{name}: {folder.name}")
            return rows
    raise SystemExit(f"no finished run called {name} on these {len(qids)} questions")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", nargs="+", required=True)
    p.add_argument("--split")
    p.add_argument("--n", type=int)
    p.add_argument("--holdout-from", type=int)
    p.add_argument("--limit", type=int, help="use only the first questions of the subset")
    p.add_argument("--frames", type=int, default=16)
    p.add_argument("--seconds", type=float, default=5.0, help="length of every evidence span")
    p.add_argument("--backend", choices=["qwen", "mock"])
    a = p.parse_args()

    cfg = load_config()
    for section, key, value in [("data", "split", a.split), ("data", "n", a.n),
                                ("data", "holdout_from", a.holdout_from), ("model", "backend", a.backend)]:
        if value is not None:
            cfg[section][key] = value
    samples = select_samples(cfg)
    runs = {name: find_run(name, cfg, {s.qid for s in samples}) for name in a.runs}
    samples = samples[:a.limit]

    d = cfg["data"]
    out = ROOT / "results" / "evidence" / (f"{cfg['model']['backend']}_{d['split']}_n{d['n']}_from{d['holdout_from']}"
                                           f"_f{a.frames}_s{a.seconds:g}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["qid"], r["condition"], json.dumps(r["times"])): r for r in read_jsonl(out)}
    vlm = build_vlm(cfg)
    results: dict[str, list[dict]] = {}
    with open(out, "a", encoding="utf-8") as f:
        for s in tqdm(samples, desc="evidence test"):
            with Video(s.video_path, cfg["model"]["frame_size"]) as video:
                # "true" keeps its own length: it is a reference, not a competitor
                spans = {"true": s.segments, "random": [random_window(s.qid, video.duration, a.seconds, cfg["seed"])]}
                for name, rows in runs.items():
                    spans[name] = [window(rows[s.qid]["pred_segment"], video.duration, a.seconds)]
                conditions = {"whole video": [[0.0, video.duration]]}
                for name, x in spans.items():
                    conditions[f"only {name}"] = x
                    conditions[f"without {name}"] = outside(x, video.duration)
                for condition, x in conditions.items():
                    times = [round(t, 3) for t in spread(x, a.frames)]
                    key = (s.qid, condition, json.dumps(times))
                    if key not in done:
                        # times is empty only if the true evidence is the whole video: then nothing is shown
                        content = with_timestamps({t: video.frame(t) for t in times})
                        probs = vlm.choose([*content, PROMPT.format(question=s.prompt())],
                                           list(LETTERS[:len(s.options)])).probs
                        done[key] = {"qid": s.qid, "condition": condition, "times": times, "answer": s.answer,
                                     "prediction": probs.index(max(probs)), "probs": [round(q, 4) for q in probs],
                                     "segments": s.segments, "pred_segment": None}
                        f.write(json.dumps(done[key]) + "\n")
                        f.flush()
                    results.setdefault(condition, []).append(done[key])

    whole = results["whole video"]
    print(f"\n{'condition':34s} Acc   answer changed against the whole video")
    for condition, rows in results.items():
        acc = 100 * sum(r["prediction"] == r["answer"] for r in rows) / len(rows)
        changed = 100 * sum(r["prediction"] != w["prediction"] for r, w in zip(rows, whole)) / len(rows)
        print(f"{condition:34s} {acc:5.1f} {changed:5.1f}")
    print("\nAccuracy against the random span [95 % interval over videos]")
    for name in ["true", *runs]:
        shown = paired_difference(results[f"only {name}"], results["only random"], "Acc")
        removed = paired_difference(results["without random"], results[f"without {name}"], "Acc")
        print(f"{name:26s} gain when shown {shown[0]:+.1f} [{shown[1]:+.1f}, {shown[2]:+.1f}]"
              f"   loss when removed {removed[0]:+.1f} [{removed[1]:+.1f}, {removed[2]:+.1f}]")


if __name__ == "__main__":
    main()
