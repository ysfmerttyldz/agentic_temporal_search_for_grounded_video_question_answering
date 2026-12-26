"""Run one method over a list of samples and store config, predictions, traces and metrics.

A run folder is keyed by its settings, so an interrupted run continues where it stopped.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import yaml
from tqdm.auto import tqdm

from src.agent.loop import run_agent
from src.agent.scan import run_scan
from src.baselines.single_pass import run_blind, run_single_pass
from src.config import ROOT, data_root
from src.data.samples import Sample, load_samples
from src.eval.metrics import evaluate
from src.models.vlm import Meter, peak_memory_gb, reset_peak_memory
from src.video.frames import Video
from src.video.retriever import MockRetriever, SiglipRetriever

def select_samples(cfg: dict) -> list[Sample]:
    """The questions described by the `data` section. Question types only apply to NExT-GQA."""
    d = cfg["data"]
    return load_samples(d["dataset"], data_root(cfg), d["split"], d["n"], cfg["seed"],
                        d["qtypes"] if d["dataset"] == "nextgqa" else None, d["holdout_from"])


METHODS = {"blind": run_blind, "baseline": run_single_pass, "agent": run_agent, "scan": run_scan}


def build_retriever(cfg: dict):
    if cfg["model"]["backend"] == "mock":
        return MockRetriever()
    r = cfg["retriever"]
    return SiglipRetriever(r["name"], r["fps"], ROOT / r["cache_dir"], revision=r["revision"])


def run_id(method: str, cfg: dict, label: str | None = None) -> str:
    """Readable name plus a hash of the settings and of all code that can change the predictions,
    so that old predictions are never mixed with those of a changed method."""
    keys = ["seed", "data", "model"] + {"blind": [], "baseline": ["baseline", "retriever"], "agent": ["agent", "retriever"],
                                          "scan": ["scan"]}[method]
    src = ROOT / "src"
    folders = [src / "agent" if method in ("agent", "scan") else src / "baselines", src / "data", src / "models", src / "video"]
    files = [src / "parsing.py", src / "prediction.py", *(p for f in folders for p in sorted(f.glob("*.py")))]
    code = "".join(p.read_text(encoding="utf-8") for p in files)
    digest = hashlib.md5((json.dumps({k: cfg[k] for k in keys}, sort_keys=True) + code).encode()).hexdigest()[:8]
    d = cfg["data"]
    return "_".join(filter(None, [cfg["model"]["backend"], d["dataset"], d["split"], method, label, digest]))


def read_jsonl(path: Path) -> list[dict]:
    """All complete lines. A process that was stopped while writing can leave half a line at the end; it is cut off,
    so that the question runs again and new lines start on a line of their own."""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        start = text.rfind("\n") + 1
        try:
            json.loads(text[start:])
            text += "\n"  # the line is complete, only its end is missing
        except json.JSONDecodeError:
            text = text[:start]
        path.write_text(text, encoding="utf-8")
    return [json.loads(x) for x in text.splitlines()]


def run_method(method: str, samples: list[Sample], vlm, retriever, cfg: dict,
               label: str | None = None, out_root: Path = ROOT / "results" / "runs") -> tuple[dict, list[dict]]:
    out = out_root / run_id(method, cfg, label)
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    done = {r["qid"]: r for r in read_jsonl(out / "preds.jsonl")}
    read_jsonl(out / "traces.jsonl")  # repairs a half-written last line

    with open(out / "preds.jsonl", "a", encoding="utf-8") as preds, \
            open(out / "traces.jsonl", "a", encoding="utf-8") as traces:
        for s in tqdm([s for s in samples if s.qid not in done], desc=label or method):
            meter = Meter(vlm)
            index_start = time.perf_counter()
            if retriever is not None:  # SigLIP reads every video once; the result is cached and timed separately
                with Video(s.video_path, cfg["model"]["frame_size"]) as video:
                    retriever.index(video)
            index_seconds = time.perf_counter() - index_start
            reset_peak_memory()
            start = time.perf_counter()
            with Video(s.video_path, cfg["model"]["frame_size"]) as video:
                p = METHODS[method](s, video, meter, cfg, retriever)
            done[s.qid] = {"qid": s.qid, "qtype": s.qtype, "answer": s.answer, "prediction": p.answer,
                           "segments": s.segments, "pred_segment": p.segment, "n_frames": p.n_frames,
                           "stop": p.stop, **meter.usage,
                           # includes video decoding and search, but not the SigLIP index of the video
                           "total_seconds": time.perf_counter() - start, "peak_gpu_gb": peak_memory_gb(),
                           "index_seconds": index_seconds}  # close to 0 when the index was cached
            traces.write(json.dumps({"qid": s.qid, "trace": p.trace}) + "\n")
            preds.write(json.dumps(done[s.qid]) + "\n")
            traces.flush(), preds.flush()

    records = [done[s.qid] for s in samples]
    metrics = evaluate(records)
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics, records


def load_trace(method: str, cfg: dict, qid: str, label: str | None = None,
               out_root: Path = ROOT / "results" / "runs") -> list[dict]:
    path = out_root / run_id(method, cfg, label) / "traces.jsonl"
    return next(r["trace"] for r in read_jsonl(path) if r["qid"] == qid)
