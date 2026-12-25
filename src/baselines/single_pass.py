"""Baselines: one VLM call, no tools and no second look.

They differ only in the frames: uniform (main baseline), the whole video at one
frame per second, the frames most similar to the question
(retrieval without an agent) or frames of the true evidence (upper bound).
"""

from __future__ import annotations

from src.data.samples import LETTERS, Sample
from src.parsing import parse_answer, parse_json, parse_segment
from src.prediction import Prediction, with_timestamps
from src.video.frames import Video, uniform_times
from src.video.retriever import top_k_times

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


def pick_times(sample: Sample, video: Video, retriever, how: str, n: int) -> list[float]:
    if how == "siglip":
        times, scores = retriever.scores(video, [sample.question])
        return top_k_times(times, scores, n, min_gap=0)
    if how == "dense":  # one frame per second; only videos longer than n seconds are thinned out
        return uniform_times(0, video.duration, min(n, max(1, round(video.duration))))
    if how == "oracle":
        # Spread the frames over all true segments in proportion to their length.
        total = sum(b - a for a, b in sample.segments)
        times = [t for a, b in sample.segments for t in uniform_times(a, b, max(1, round(n * (b - a) / total)))]
        return sorted(set(times))[:n]
    return uniform_times(0, video.duration, n)


def run_single_pass(sample: Sample, video: Video, vlm, cfg: dict, retriever=None) -> Prediction:
    how = cfg["baseline"]["frames"]
    frames = {t: video.frame(t) for t in pick_times(sample, video, retriever, how, cfg["baseline"]["n_frames"])}
    text = vlm.generate(with_timestamps(frames)
                        + [PROMPT.format(duration=video.duration, question=sample.prompt())])
    reply = parse_json(text)
    # If the JSON is broken, still accept a reply that starts with the option letter.
    answer = parse_answer(reply.get("answer") if reply else text)
    segment = sample.segments[0] if how == "oracle" else parse_segment(reply.get("segment"), video.duration)
    return Prediction(answer, segment, len(frames), "single_pass",
                      [{"step": "answer", "times": list(frames), "raw": text}])
