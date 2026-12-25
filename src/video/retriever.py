"""Text-to-frame retrieval used by the agent's `search` tool."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from src.video.frames import Video


def top_k_times(times: np.ndarray, scores: np.ndarray, k: int, min_gap: float = 1.5) -> list[float]:
    """Best k timestamps, at least min_gap seconds apart, in chronological order."""
    picked: list[float] = []
    for i in np.argsort(-scores):
        if all(abs(times[i] - p) >= min_gap for p in picked):
            picked.append(float(times[i]))
        if len(picked) == k:
            break
    return sorted(picked)


class SiglipRetriever:
    """SigLIP embeddings at a fixed frame rate, cached on disk per video."""

    def __init__(self, name: str, fps: float, cache_dir: str | Path, device: str | None = None):
        import torch
        from transformers import AutoModel, AutoProcessor

        self.torch, self.fps = torch, fps
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.cache = Path(cache_dir) / f"{name.replace('/', '--')}_{fps}fps"
        self.model = AutoModel.from_pretrained(name).to(self.device).eval()
        self.processor = AutoProcessor.from_pretrained(name)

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
        np.savez(path, times=times, feats=feats)
        return times, feats

    def search(self, video: Video, text: str, k: int) -> list[float]:
        times, feats = self.index(video)
        tokens = self.processor(text=[text], padding="max_length", truncation=True, return_tensors="pt")
        query = self._encode("get_text_features", **tokens)[0]
        return top_k_times(times, feats @ query, k)


class MockRetriever:
    """Deterministic pseudo-random scores. For tests only."""

    def search(self, video: Video, text: str, k: int) -> list[float]:
        times = np.arange(0, video.duration, 1.0)
        seed = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
        return top_k_times(times, np.random.default_rng(seed).random(len(times)), k)
