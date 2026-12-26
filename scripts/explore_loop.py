"""Which loop should follow the scan? Collect every close look that a candidate loop could ask for.

    python scripts/explore_loop.py tuning        # the 100 tuning questions
    python scripts/explore_loop.py new --n 200   # validation questions on videos no other run has used

For every question the scan runs once without a loop. Then the model answers from several sets of frames, so that all
candidate loops and stopping rules can be compared afterwards on the same answers, without the GPU:

  single     the best moment of one option (for the three most believed options): the first version of the loop
  duel       the best moments of the two most believed options together
  duel_wide  the same, plus frames of the whole video, so that the context is not lost
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tqdm.auto import tqdm  # noqa: E402

from src.agent.scan import ANSWER, EPS, evidence_curves, run_scan, window  # noqa: E402
from src.config import ROOT, apply_ablation, load_config  # noqa: E402
from src.data.samples import LETTERS  # noqa: E402
from src.models.vlm import Meter, build_vlm  # noqa: E402
from src.prediction import with_timestamps  # noqa: E402
from src.runner import read_jsonl, select_samples  # noqa: E402
from src.video.frames import Video, uniform_times  # noqa: E402


def questions(cfg: dict, part: str, n: int) -> list:
    """The tuning questions, or questions on videos of neither the tuning nor the 200 held-out questions."""
    def pick(n: int, holdout_from: int | None = None) -> list:
        return select_samples({**cfg, "data": {**cfg["data"], "split": "val", "n": n, "holdout_from": holdout_from}})
    tuning = pick(100)
    if part == "tuning":
        return tuning[:n]
    used = {s.video_path for s in tuning + pick(200, 100)}
    free = [s for s in pick(10**6) if s.video_path not in used]
    return random.Random(cfg["seed"]).sample(free, min(n, len(free)))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("part", choices=["tuning", "new"])
    p.add_argument("--n", type=int, default=100)
    p.add_argument("--backend", choices=["qwen", "mock"])
    a = p.parse_args()
    cfg = apply_ablation(load_config(), "scan_no_loop")
    cfg["model"]["backend"] = a.backend or cfg["model"]["backend"]
    c = cfg["scan"]
    out = ROOT / "results" / "explore" / f"loop_{cfg['model']['backend']}_{a.part}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["qid"] for r in read_jsonl(out)}
    todo = [s for s in questions(cfg, a.part, a.n) if s.qid not in done]
    vlm = Meter(build_vlm(cfg)) if todo else None
    with open(out, "a", encoding="utf-8") as f:
        for s in tqdm(todo, desc=a.part):
            with Video(s.video_path, cfg["model"]["frame_size"]) as v:
                glance, scan = run_scan(s, v, vlm, cfg).trace[:2]
                g, times = np.array(json.loads(glance["raw"])), np.array(scan["times"])
                event = None if scan["event"] is None else np.array(scan["event"])
                curves = evidence_curves(np.array(scan["options"]), event, times, scan["relation"], c["horizon"])
                belief = np.log(g + EPS) + c["evidence_weight"] * np.log(curves.max(1) + EPS)
                order = [int(i) for i in belief.argsort()[::-1]]

                def moment(option: int) -> list[float]:
                    centre = float(times[curves[option].argmax()])
                    return uniform_times(*window(centre, 2 * c["window_seconds"], v.duration), c["close_frames"])

                def ask(frame_times: list[float]) -> list[float]:
                    prompt = ANSWER.format(duration=v.duration, question=s.prompt())
                    frames = {t: v.frame(t) for t in sorted(set(frame_times))}
                    return vlm.choose(with_timestamps(frames) + [prompt], list(LETTERS[:len(s.options)]))

                both = moment(order[0]) + moment(order[1])
                looks = {f"single_{i}": ask(moment(order[i])) for i in range(3)}
                looks["duel"] = ask(both)
                looks["duel_wide"] = ask(both + uniform_times(0, v.duration, 16))
                f.write(json.dumps({"qid": s.qid, "answer": s.answer, "segments": s.segments, "duration": v.duration,
                                    "glance": g.tolist(), "belief": belief.tolist(), "order": order,
                                    "best": [window(float(times[i]), c["window_seconds"], v.duration)
                                             for i in curves.argmax(1)], "looks": looks}) + "\n")
                f.flush()
    print(f"{out}: {len(read_jsonl(out))} questions")


if __name__ == "__main__":
    main()
