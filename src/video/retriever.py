"""Text-to-frame retrieval used by the agent's `search` tool."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from src.video.frames import Video


def top_k_times(times: np.ndarray, scores: np.ndarray, k: int, min_gap: float = 1.5) -> list[float]:
    """Best k timestamps, at least min_gap seconds apart, in chronological order."""
    picked: list[float] = []
    if k <= 0:
        return picked
    for i in np.argsort(-scores):
        if all(abs(times[i] - p) >= min_gap for p in picked):
            picked.append(float(times[i]))
        if len(picked) == k:
            break
    return sorted(picked)


def peak_segment(times: np.ndarray, scores: np.ndarray, t: float) -> list[float]:
    """Contiguous span around t whose scores stay above half of the peak's height over the mean."""
    i = int(np.abs(times - t).argmin())
    level = scores.mean() + 0.5 * (scores[i] - scores.mean())
    a = b = i
    while a > 0 and scores[a - 1] >= level:
        a -= 1
    while b < len(times) - 1 and scores[b + 1] >= level:
        b += 1
    half = (times[1] - times[0]) / 2 if len(times) > 1 else 0.5
    return [float(max(0.0, times[a] - half)), float(times[b] + half)]


class SiglipRetriever:
    """SigLIP embeddings at a fixed frame rate, cached on disk per video."""

    def __init__(self, name: str, fps: float, cache_dir: str | Path, device: str | None = None,
                 revision: str | None = None):
        import torch
        from transformers import AutoModel, AutoProcessor

        self.torch, self.fps = torch, fps
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.cache = Path(cache_dir) / f"{name.replace('/', '--')}_{fps}fps"
        self.model = AutoModel.from_pretrained(name, revision=revision).to(self.device).eval()
        self.processor = AutoProcessor.from_pretrained(name, revision=revision)

    def _encode(self, method: str, **inputs) -> np.ndarray:
        with self.torch.inference_mode():
            out = getattr(self.model, method)(**{k: v.to(self.device) for k, v in inputs.items()})
        # transformers 5 returns an output object here, transformers 4 a tensor
        feats = getattr(out, "pooler_output", out).float()
        return self.torch.nn.functional.normalize(feats, dim=-1).cpu().numpy()

    def index(self, video: Video) -> tuple[np.ndarray, np.ndarray]:
        path = self.cache / f"{video.path.stem}.npz"
        if path.exists():
            z = np.load(path)
            return z["times"], z["feats"]
        times = np.arange(0, video.duration, 1 / self.fps)
        feats = []
        for i in range(0, len(times), 32):
            images = [video.frame(t) for t in times[i:i + 32]]
            feats.append(self._encode("get_image_features",
                                      **self.processor(images=images, return_tensors="pt")))
        feats = np.concatenate(feats)
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part.npz")  # a stopped run must not leave half a file behind
        np.savez(part, times=times, feats=feats)
        part.replace(path)
        return times, feats

    def scores(self, video: Video, texts: list[str]) -> tuple[np.ndarray, np.ndarray]:
        """Frame times and their similarity to the sum of the text embeddings."""
        times, feats = self.index(video)
        tokens = self.processor(text=[t.lower() for t in texts], padding="max_length", max_length=64,
                                truncation=True, return_tensors="pt")
        return times, feats @ self._encode("get_text_features", **tokens).sum(axis=0)


class MockRetriever:
    """Deterministic pseudo-random scores. For tests only."""

    def index(self, video: Video) -> None:
        """Nothing to compute."""

    def scores(self, video: Video, texts: list[str]) -> tuple[np.ndarray, np.ndarray]:
        times = np.arange(0, video.duration, 1.0)
        seed = int(hashlib.md5(" ".join(texts).encode()).hexdigest()[:8], 16)
        return times, np.random.default_rng(seed).random(len(times))
