"""Compute and cache the SigLIP2 frame embeddings of a split, so that agent runs start fast.

    python scripts/precompute_embeddings.py --split val --n 100
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tqdm import tqdm  # noqa: E402

from src.config import data_root, load_config  # noqa: E402
from src.data.samples import load_samples  # noqa: E402
from src.runner import build_retriever  # noqa: E402
from src.video.frames import Video  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset", default="nextgqa")
    p.add_argument("--split", default="val")
    p.add_argument("--n", type=int)
    a = p.parse_args()

    cfg = load_config()
    samples = load_samples(a.dataset, data_root(cfg), a.split, a.n, cfg["seed"])
    retriever = build_retriever(cfg)
    for path in tqdm(sorted({s.video_path for s in samples})):
        with Video(path, cfg["model"]["frame_size"]) as video:
            retriever.index(video)


if __name__ == "__main__":
    main()
