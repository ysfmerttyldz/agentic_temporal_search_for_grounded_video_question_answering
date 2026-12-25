"""Result type shared by the baseline and the agent."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Prediction:
    answer: int | None               # None = the model gave no valid option (counted as wrong)
    segment: list[float] | None      # seconds
    n_frames: int                    # distinct frames looked at
    stop: str                        # why the method stopped
    trace: list[dict] = field(default_factory=list)


def with_timestamps(frames: dict[float, object]) -> list:
    """{time: image} -> ['t=1.0s', image, ...] in chronological order."""
    return [x for t in sorted(frames) for x in (f"t={t:.1f}s", frames[t])]
