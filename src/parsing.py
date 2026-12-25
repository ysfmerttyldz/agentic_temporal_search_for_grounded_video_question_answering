"""Tolerant parsing of model output. Small VLMs do not always return clean JSON."""

from __future__ import annotations

import json
import re

from src.data.samples import LETTERS


SPAN = re.compile(r"\[\s*(\d+(?:\.\d+)?)\s*s?\s*(?:,|-|\u2013|to)\s*(\d+(?:\.\d+)?)\s*s?\s*\]")


def parse_json(text: str) -> dict:
    """First JSON object found in the text, or {} if there is none.

    Time spans such as [1.4 - 4.2] or [1.4s, 4.2s] are not valid JSON but clearly meant, so they are repaired.
    """
    text = SPAN.sub(r"[\1, \2]", text)
    decoder = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = decoder.raw_decode(text[m.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    return {}


def parse_answer(value) -> int | None:
    """'B', 'b.', '(B) red car' -> 1. None if no option letter is given."""
    m = re.match(r"\s*\(?([A-Ea-e])(?![A-Za-z])", str(value)) if value is not None else None
    return LETTERS.index(m.group(1).upper()) if m else None


RELATION = re.compile(r"\b(after|before)\b\s+(.+)$", re.IGNORECASE)
POSITION = re.compile(r"\s*\b(?:right\s+)?(?:(?:at|in|near|towards?)\s+)?(?:the\s+)?(start|beginning|middle|end)\b"
                      r"(?:\s+of\s+(?:the\s+)?(?:video|clip))?\s*$", re.IGNORECASE)


def parse_relation(question: str) -> tuple[str, str, float | None] | None:
    """Split "what did he do after sitting down at the start" into ("after", "sitting down", 0.0).

    The last value is where in the video the event is said to happen (0 = start, 1 = end), if stated.
    Uses only the question text, never the dataset's question type.
    """
    m = RELATION.search(question.strip().rstrip("?"))
    if not m:
        return None
    event, where = m.group(2), None
    if re.match(r"(and|or)\b", event, re.IGNORECASE):  # "before and after": there is no single direction
        return None
    if not question[:m.start()].strip():  # "After sitting down, what did he do": the event ends at the comma
        event = event.split(",")[0]
    if p := POSITION.search(event):
        where = {"start": 0.0, "beginning": 0.0, "middle": 0.5, "end": 1.0}[p.group(1).lower()]
        event = event[:p.start()] or event
    return m.group(1).lower(), event.strip(), where


def parse_float(value, default: float | None = None) -> float | None:
    """Leading number of a value such as 12, "12.5" or "12.5s"; the default if there is none."""
    m = re.match(r"\s*(-?\d+(?:\.\d+)?)\s*(?:s|sec|seconds)?\s*$", str(value))
    return float(m.group(1)) if m else default


def parse_segment(value, duration: float, min_len: float = 1.0) -> list[float] | None:
    """Clamp to the video and enforce a minimum length.

    The official metric gives IoP = 1 to a zero-length segment inside the ground truth,
    so point predictions would inflate the grounding score.
    """
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    numbers = [parse_float(v) for v in value]
    if None in numbers:
        return None
    t0, t1 = sorted(min(max(v, 0.0), duration) for v in numbers)
    if t1 - t0 < min_len:
        mid = (t0 + t1) / 2
        t0 = max(0.0, min(mid - min_len / 2, duration - min_len))
        t1 = min(duration, t0 + min_len)
    return [round(t0, 2), round(t1, 2)]
