"""Adaptive search: would the scan agent find the same evidence if it looked at fewer clips?

A side comparison, computed from the stored clip scores of a scan run. The search starts with a few clips spread over
the video and chooses every next clip from what it has seen so far. It only receives the scores of the clips it asks
for, so the result is what the model would have given, without using the GPU again. Running time is not measured.

The idea and the first version of the search were written with OpenAI Codex.
"""

from __future__ import annotations

import json
from collections.abc import Callable

import numpy as np

from src.agent.scan import EPS, evidence_curves, softmax, window

# Fixed on 26 December, before the first scan run on test. "clips" is the number of clips the search starts with.
VARIANTS = {
    "scan_no_loop": {"budget": None, "clips": None, "smooth": 0.0},          # every clip, no close look
    "scan_no_loop_smooth": {"budget": None, "clips": None, "smooth": 0.25},  # the neighbours of a clip count too
    "uniform_clips_96": {"budget": 96, "clips": None, "smooth": 0.25},       # same budget, clips evenly spread
    "adaptive_96": {"budget": 96, "clips": 10, "smooth": 0.25},
}


def search(glance: np.ndarray, centres: np.ndarray, relation: str | None,
           observe: Callable[[int], tuple[float | None, list[float]]], c: dict, budget: int | None,
           clips: int | None, smooth: float, glance_frames: int) -> tuple[int, int, list[int]]:
    """Answer, clip of the evidence, and the clips that were looked at, in order.

    observe(i) gives the scores of clip i for the event (None without one) and for each option.
    """
    n = len(centres)
    cap = n if budget is None else min(n, (budget - glance_frames) // c["clip_frames"])
    start = cap if clips is None else min(cap, clips)
    order = [int((i + 0.5) * n / start) for i in range(start)]
    seen = {i: observe(i) for i in order}
    while True:
        ids = np.array(sorted(seen))
        events = np.array([seen[i][0] for i in ids]) if relation else None
        options = np.array([seen[i][1] for i in ids]).T
        evidence = evidence_curves(options, events, centres[ids], relation, c["horizon"])
        belief = softmax(np.log(glance + EPS) + c["evidence_weight"] * np.log(evidence.max(1) + EPS))
        if len(seen) >= cap:
            break
        # Next clip: beside strong evidence, on the right side of the event, or far from everything seen so far.
        support, priority = belief @ evidence, np.zeros(n)
        for j, i in enumerate(ids):
            targets = [(i - 1, support[j]), (i + 1, support[j])]
            if relation:
                targets.append((i + (1 if relation == "after" else -1), events[j]))
            for k, value in targets:
                if 0 <= k < n:
                    priority[k] = max(priority[k], value)
        distance = np.abs(np.arange(n)[:, None] - ids).min(axis=1)
        priority += 0.15 * distance / distance.max()
        priority[ids] = -np.inf
        order.append(int(priority.argmax()))
        seen[order[-1]] = observe(order[-1])
    answer = int(belief.argmax())
    curve = np.zeros(n + 2)
    curve[ids + 1] = evidence[answer]
    score = curve[1:-1] + smooth * (curve[:-2] + curve[2:])
    return answer, int(ids[score[ids].argmax()]), order


def replay(trace: list[dict], c: dict, variant: dict) -> dict:
    """Prediction of a variant from the stored trace of the scan agent."""
    glance, scan = trace[:2]
    duration = glance["times"][0] + glance["times"][-1]  # the frames are the middles of equal parts
    centres, events, options = np.array(scan["times"]), scan["event"], scan["options"]
    answer, clip, order = search(np.array(json.loads(glance["raw"])), centres, scan["relation"],
                                 lambda i: (events[i] if events else None, [o[i] for o in options]), c,
                                 glance_frames=len(glance["times"]), **variant)
    return {"prediction": answer, "pred_segment": window(float(centres[clip]), c["window_seconds"], duration),
            "images": len(glance["times"]) + c["clip_frames"] * len(order), "all_clips": len(order) == len(centres)}
