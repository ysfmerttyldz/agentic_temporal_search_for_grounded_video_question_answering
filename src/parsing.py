"""Tolerant parsing of model output. Small VLMs do not always return clean JSON."""

from __future__ import annotations

import json
import re

from src.data.samples import LETTERS


def parse_json(text: str) -> dict:
    """First JSON object found in the text, or {} if there is none."""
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


def parse_float(value, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_segment(value, duration: float, min_len: float = 1.0) -> list[float] | None:
    """Clamp to the video and enforce a minimum length.

    The official metric gives IoP = 1 to a zero-length segment inside the ground truth,
    so point predictions would inflate the grounding score.
    """
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    try:
        t0, t1 = sorted(min(max(float(v), 0.0), duration) for v in value)
    except (TypeError, ValueError):
        return None
    if t1 - t0 < min_len:
        mid = (t0 + t1) / 2
        t0 = max(0.0, min(mid - min_len / 2, duration - min_len))
        t1 = min(duration, t0 + min_len)
    return [round(t0, 2), round(t1, 2)]
