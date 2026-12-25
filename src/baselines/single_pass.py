"""Baseline: one VLM call on uniformly sampled frames, no tools and no second look."""

from __future__ import annotations

from src.data.samples import LETTERS, Sample
from src.parsing import parse_answer, parse_json, parse_segment
from src.prediction import Prediction, with_timestamps
from src.video.frames import Video, uniform_times

PROMPT = """The images are frames of one video of {duration:.0f} seconds, each preceded by its timestamp.
{question}

Choose the best option and give the time span in seconds that shows the evidence.
Reply with JSON only: {{"answer": "<A-E>", "segment": [<start>, <end>]}}"""


BLIND_PROMPT = """Answer the question about a video that you cannot see.
{question}

Reply with the option letter only."""


def run_blind(sample: Sample, video: Video, vlm, cfg: dict, retriever=None) -> Prediction:
    """Control without any frame: how far do language shortcuts alone get? The segment is a fixed guess."""
    probs = vlm.choose([BLIND_PROMPT.format(question=sample.prompt())], list(LETTERS[:len(sample.options)]))
    mid = video.duration / 2
    return Prediction(probs.index(max(probs)), parse_segment([mid, mid], video.duration), 0, "blind",
                      [{"step": "answer", "raw": str([round(p, 3) for p in probs])}])


def run_single_pass(sample: Sample, video: Video, vlm, cfg: dict, retriever=None) -> Prediction:
    frames = {t: video.frame(t) for t in uniform_times(0, video.duration, cfg["baseline"]["n_frames"])}
    text = vlm.generate(with_timestamps(frames)
                        + [PROMPT.format(duration=video.duration, question=sample.prompt())])
    reply = parse_json(text)
    # If the JSON is broken, still accept a reply that starts with the option letter.
    answer = parse_answer(reply.get("answer") if reply else text)
    return Prediction(answer, parse_segment(reply.get("segment"), video.duration), len(frames),
                      "single_pass", [{"step": "answer", "raw": text}])
