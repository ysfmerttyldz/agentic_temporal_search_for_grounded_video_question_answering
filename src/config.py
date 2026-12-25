"""Load configs/default.yaml and resolve paths."""

from __future__ import annotations

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_config(path: str | Path = ROOT / "configs" / "default.yaml") -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def data_root(cfg: dict) -> Path:
    return (ROOT / os.environ.get("AID401_DATA", cfg["data"]["root"])).resolve()


def apply_ablation(cfg: dict, name: str | None) -> dict:
    """Return a copy of cfg with the named ablation applied to the agent section."""
    if name is None:
        return cfg
    return {**cfg, "agent": {**cfg["agent"], **cfg["ablations"][name]}}
