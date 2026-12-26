"""Does the answer depend on the evidence a method shows?

The same model answers again with the same number of frames, once from the evidence alone and once from the
video without it. A random span of the same length is the control: useful evidence should be worth more than
the random span when it is shown, and cost more when it is removed. The method itself is not run again.
"""

from __future__ import annotations

import random

PROMPT = """The images are frames of one video, each preceded by its timestamp.
{question}

Reply with the option letter only."""


def window(segment: list[float] | None, duration: float, length: float) -> list[float]:
    """A span of fixed length around the middle of `segment`, so that no method gains from longer evidence.
    At most half of the video, so that something is left when it is removed. No segment = middle of the video."""
    length = min(length, duration / 2)
    middle = sum(segment) / 2 if segment else duration / 2
    start = min(max(0.0, middle - length / 2), duration - length)
    return [start, start + length]


def random_window(qid: str, duration: float, length: float, seed: int) -> list[float]:
    """The same span for a question in every run. It may touch the true evidence, as a blind guess would."""
    return window([random.Random(f"{seed}_{qid}").uniform(0, duration)] * 2, duration, length)


def outside(spans: list[list[float]], duration: float) -> list[list[float]]:
    """The parts of the video that no span covers."""
    left, end = [], 0.0
    for a, b in sorted(spans):
        if a > end:
            left.append([end, a])
        end = max(end, b)
    return left + ([[end, duration]] if end < duration else [])


def spread(spans: list[list[float]], n: int) -> list[float]:
    """n moments evenly spread over the spans, as if they were cut out and joined."""
    total = sum(b - a for a, b in spans)
    times = []
    for i in range(n):
        rest = (i + 0.5) * total / n
        for a, b in spans:
            if rest <= b - a:
                times.append(a + rest)
                break
            rest -= b - a
    return times
