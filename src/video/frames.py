"""Frame extraction by timestamp."""

from __future__ import annotations

from pathlib import Path

import cv2
from PIL import Image


class Video:
    """Random access to frames of one video. Use as a context manager."""

    def __init__(self, path: str | Path, size: int = 448):
        self.path, self.size = Path(path), size
        self.cap = cv2.VideoCapture(str(path))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.n_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if not self.cap.isOpened() or self.fps <= 0 or self.n_frames <= 0:
            raise OSError(f"cannot read video: {path}")
        self.duration = self.n_frames / self.fps

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.cap.release()

    def frame(self, t: float) -> Image.Image:
        """Frame at time t in seconds, resized so its longest side is at most `size`."""
        last = self.n_frames - 1
        target = min(max(int(t * self.fps), 0), last)
        # Some containers overstate the frame count, so step back if the tail is unreadable.
        for idx in range(target, max(target - 30, -1), -1):
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, bgr = self.cap.read()
            if ok:
                img = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
                img.thumbnail((self.size, self.size))
                return img
        raise OSError(f"no readable frame near {t:.1f}s in {self.path}")


def uniform_times(t0: float, t1: float, n: int) -> list[float]:
    """Centres of n equal bins in [t0, t1]."""
    return [round(t0 + (t1 - t0) * (i + 0.5) / n, 2) for i in range(n)]
