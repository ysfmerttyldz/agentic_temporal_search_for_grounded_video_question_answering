"""Scan agent: scan the video for evidence, then test hypotheses until one is confirmed.

Small VLMs are poor at saying *when* something happens, but good at saying *whether* a short clip shows it
(FV-Action, arXiv 2608.08315; REZE, arXiv 2608.04480). So this agent never asks for a timestamp:

  glance     answer probabilities from frames of the whole video
  scan       for every short clip: P(yes) that it shows the event of the question, and each answer option
  combine    evidence for option o at time t = option visible at t AND event visible shortly before t
             ("after" questions) or shortly after t ("before" questions)
  loop       take the most believed option, look closely at its best moment, update the belief

Stopping rule (first one that applies):
  confirmed  the close look picks the tested option with enough confidence
  settled    the most believed option was already tested
  budget     the maximum number of hypotheses was tested
"""

from __future__ import annotations

import numpy as np

from src.data.samples import LETTERS, Sample
from src.parsing import parse_relation
from src.prediction import Prediction, with_timestamps
from src.video.frames import Video, uniform_times

SHOWS = "Does this clip show the following: {what}? Answer Yes or No."

SUPPORTS = """A question about this video: {question}?
Proposed answer: {what}
Does this clip show the moment that supports this answer? Answer Yes or No."""

ANSWER = """The images are frames of one video of {duration:.0f} seconds, each preceded by its timestamp.
{question}

Answer the question from the frames. Reply with the option letter only."""

EPS = 1e-4  # keeps the logarithm finite


def clip_grid(duration: float, seconds: float, max_clips: int) -> tuple[np.ndarray, float]:
    """Centres of equally long clips that cover the video, and their length."""
    n = max(1, min(max_clips, round(duration / seconds)))
    return np.array(uniform_times(0, duration, n)), duration / n


def evidence_curves(options: np.ndarray, event: np.ndarray | None, centres: np.ndarray, relation: str | None,
                    horizon: float) -> np.ndarray:
    """Evidence per option and clip. options: (n_options, n_clips), event: (n_clips,), all probabilities.

    With an event, a clip only counts if the event is visible at most `horizon` seconds before it
    ("after") or after it ("before"). The geometric mean asks for both.
    """
    if event is None:
        return options
    gap = centres[:, None] - centres[None, :]  # time of the option clip minus time of the event clip
    if relation == "before":
        gap = -gap
    near = np.where((gap >= 0) & (gap <= horizon), event[None, :], 0.0).max(1)
    return np.sqrt(options * near)


def window(centre: float, width: float, duration: float) -> list[float]:
    """A span of the given width around the centre, moved inside the video."""
    width = min(width, duration)
    start = min(max(0.0, centre - width / 2), duration - width)
    return [round(start, 2), round(start + width, 2)]


def run_scan(sample: Sample, video: Video, vlm, cfg: dict, retriever=None) -> Prediction:
    c = cfg["scan"]
    seen: dict[float, object] = {}
    trace: list[dict] = []

    def look(times: list[float]) -> dict:
        for t in times:
            if t not in seen:
                seen[t] = video.frame(t)
        return {t: seen[t] for t in times}

    def answer_probs(step: str, times: list[float]) -> np.ndarray:
        prompt = ANSWER.format(duration=video.duration, question=sample.prompt())
        probs = vlm.choose(with_timestamps(look(times)) + [prompt], list(LETTERS[:len(sample.options)]))
        trace.append({"step": step, "times": times, "raw": str([round(p, 3) for p in probs])})
        return np.array(probs)

    # Glance: what does the whole video suggest?
    glance = answer_probs("glance", uniform_times(0, video.duration, c["glance_frames"]))

    # Scan: one short clip at a time, several yes/no questions per clip.
    parsed = parse_relation(sample.question) if c["use_event"] else None
    relation, event_text, where = parsed or (None, None, None)
    centres, length = clip_grid(video.duration, c["clip_seconds"], c["max_clips"])
    option_prompt = {"shows": SHOWS, "supports": SUPPORTS}[c["wording"]]
    questions = ([SHOWS.format(what=event_text)] if parsed else []) + [
        option_prompt.format(what=o, question=sample.question) for o in sample.options]
    rows = []
    for centre in centres:
        times = [round(float(centre + k * length / c["clip_frames"]), 2)
                 for k in np.arange(c["clip_frames"]) - (c["clip_frames"] - 1) / 2]
        rows.append([p[0] for p in vlm.choose_many(list(look(times).values()), questions, ["Yes", "No"])])
    curves = np.array(rows).T  # (question, clip)
    event, options = (curves[0], curves[1:]) if parsed else (None, curves)
    if where is not None:  # "at the start / in the middle / at the end" of the video
        event = event * np.exp(-c["position_weight"] * np.abs(centres / video.duration - where))
    evidence = evidence_curves(options, event, centres, relation, c["horizon"])
    trace.append({"step": "scan", "times": centres.tolist(), "relation": relation, "event_text": event_text,
                  "event": None if event is None else event.round(4).tolist(), "options": options.round(4).tolist()})

    # Loop: test the most believed option until one is confirmed.
    best = [window(float(centres[i]), c["window_seconds"], video.duration) for i in evidence.argmax(1)]
    belief = np.log(glance + EPS) + c["evidence_weight"] * np.log(evidence.max(1) + EPS)
    tested: list[int] = []
    stop = "budget"
    for _ in range(c["max_hypotheses"]):
        h = int(belief.argmax())
        if h in tested:
            stop = "settled"
            break
        tested.append(h)
        t0, t1 = window(sum(best[h]) / 2, 2 * c["window_seconds"], video.duration)  # with some context
        close = answer_probs(f"test {LETTERS[h]} at {best[h][0]:.1f}-{best[h][1]:.1f}s", uniform_times(t0, t1, c["close_frames"]))
        belief = belief + np.log(close + EPS)
        if close.argmax() == h and close[h] >= c["confidence"]:
            belief[h] = np.inf
            stop = "confirmed"
            break
    answer = int(belief.argmax())
    return Prediction(answer, best[answer], len(seen), stop, trace)
