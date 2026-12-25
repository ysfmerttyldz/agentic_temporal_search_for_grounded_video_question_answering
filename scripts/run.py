"""Run the baseline, the agent or an ablation from the command line.

    python scripts/run.py --method baseline
    python scripts/run.py --method agent --split test --n 500
    python scripts/run.py --method agent --ablation no_search
    python scripts/run.py --method agent --backend mock --n 3     # plumbing check, no GPU needed
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import apply_ablation, data_root, load_config  # noqa: E402
from src.data.samples import LOADERS, load_samples  # noqa: E402
from src.models.vlm import build_vlm  # noqa: E402
from src.runner import METHODS, build_retriever, run_method  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--method", choices=METHODS, required=True)
    p.add_argument("--ablation", help="name from the ablations section of the config")
    p.add_argument("--dataset", choices=LOADERS)
    p.add_argument("--split")
    p.add_argument("--n", type=int)
    p.add_argument("--backend", choices=["qwen", "mock"])
    a = p.parse_args()

    cfg = apply_ablation(load_config(), a.ablation)
    for section, key, value in [("data", "dataset", a.dataset), ("data", "split", a.split),
                                ("data", "n", a.n), ("model", "backend", a.backend)]:
        if value is not None:
            cfg[section][key] = value

    d = cfg["data"]
    samples = load_samples(d["dataset"], data_root(cfg), d["split"], d["n"], cfg["seed"])
    retriever = build_retriever(cfg) if a.method == "agent" else None
    metrics, _ = run_method(a.method, samples, build_vlm(cfg), retriever, cfg, a.ablation)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
