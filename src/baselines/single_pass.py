"""Baseline: one VLM call on uniformly sampled frames, no tools and no second look."""

from __future__ import annotations

from src.data.samples import Sample
from src.parsing import parse_answer, parse_json, parse_segment
from src.prediction import Prediction, with_timestamps
from src.video.frames import Video, uniform_times

PROMPT = """The images are frames of one video of {duration:.0f} seconds, each preceded by its timestamp.
{question}

Choose the best option and give the time span in seconds that shows the evidence.
Reply with JSON only: {{"answer": "<A-E>", "segment": [<start>, <end>]}}"""


def run_single_pass(sample: Sample, video: Video, vlm, cfg: dict, retriever=None) -> Prediction:
    frames = {t: video.frame(t) for t in uniform_times(0, video.duration, cfg["baseline"]["n_frames"])}
    text = vlm.generate(with_timestamps(frames)
                        + [PROMPT.format(duration=video.duration, question=sample.prompt())])
    reply = parse_json(text)
    # If the JSON is broken, still accept a reply that starts with the option letter.
    answer = parse_answer(reply.get("answer") if reply else text)
    return Prediction(answer, parse_segment(reply.get("segment"), video.duration), len(frames),
                      "single_pass", [{"step": "answer", "raw": text}])
