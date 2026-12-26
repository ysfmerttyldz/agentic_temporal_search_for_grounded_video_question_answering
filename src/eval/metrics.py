"""QA and grounding metrics.

Grounding follows the official NExT-GQA script (code/TempGQA/eval_ground.py): each prediction is
scored against its best-matching ground-truth segment. Unlike that script, a question without a
predicted segment counts as 0 here instead of being skipped.
"""

from __future__ import annotations


def iou_iop(gt: list[float], pred: list[float]) -> tuple[float, float]:
    inter = max(0.0, min(gt[1], pred[1]) - max(gt[0], pred[0]))
    union = max(gt[1], pred[1]) - min(gt[0], pred[0])
    length = pred[1] - pred[0]
    if length <= 0:  # official convention for point predictions
        return 0.0, float(gt[0] <= pred[0] <= gt[1])
    return (inter / union if union > 0 else 0.0), inter / length


def _mean(xs) -> float:
    xs = list(xs)
    return 100 * sum(xs) / len(xs) if xs else float("nan")


def evaluate(records: list[dict]) -> dict:
    """records: dicts with answer, prediction, qtype, segments, pred_segment and usage. Values in %."""
    correct = [r["prediction"] == r["answer"] for r in records]
    out = {"n": len(records), "Acc": _mean(correct)}
    for group in sorted({r["qtype"][0] for r in records}):
        out[f"Acc_{group}"] = _mean(c for c, r in zip(correct, records) if r["qtype"][0] == group)

    grounded = [(c, r) for c, r in zip(correct, records) if r["segments"]]
    if grounded:
        ious, iops = [], []
        for _, r in grounded:
            pairs = [iou_iop(g, r["pred_segment"]) for g in r["segments"]] if r["pred_segment"] else [(0.0, 0.0)]
            ious.append(max(p[0] for p in pairs))
            iops.append(max(p[1] for p in pairs))
        out |= {"mIoP": _mean(iops), "IoP@0.5": _mean(x >= 0.5 for x in iops),
                "mIoU": _mean(ious), "IoU@0.5": _mean(x >= 0.5 for x in ious),
                "Acc@GQA": _mean(c and x >= 0.5 for (c, _), x in zip(grounded, iops)),
                # IoP rewards very short segments, so also report a version based on IoU
                # (threshold 0.3 as in DiffGround, arXiv 2610.25570).
                "Acc@GQA_IoU": _mean(c and x >= 0.3 for (c, _), x in zip(grounded, ious)),
                # Is the evidence right more often when the answer is right?
                "IoP@0.5|right": _mean(x >= 0.5 for (c, _), x in zip(grounded, iops) if c),
                "IoP@0.5|wrong": _mean(x >= 0.5 for (c, _), x in zip(grounded, iops) if not c)}
        lengths = [r["pred_segment"][1] - r["pred_segment"][0] for _, r in grounded if r["pred_segment"]]
        out["avg_segment_seconds"] = sum(lengths) / len(lengths) if lengths else float("nan")
    for key in ("n_frames", "images", "calls", "input_tokens", "output_tokens", "model_seconds", "total_seconds"):
        if all(key in r for r in records):  # runs from before 26 December have no image count
            out[f"avg_{key}"] = sum(r[key] for r in records) / len(records)
    if all("peak_gpu_gb" in r for r in records):
        out["max_gpu_gb"] = max(r["peak_gpu_gb"] for r in records)
    return out


def outcomes(record: dict) -> dict:
    """The per-question values behind the main metrics, in %."""
    pairs = [iou_iop(g, record["pred_segment"]) for g in record["segments"]] if record["pred_segment"] else []
    iou, iop = max((p[0] for p in pairs), default=0.0), max((p[1] for p in pairs), default=0.0)
    right = record["prediction"] == record["answer"]
    return {"Acc": 100.0 * right, "Acc@GQA": 100.0 * (right and iop >= 0.5),
            "Acc@GQA_IoU": 100.0 * (right and iou >= 0.3), "mIoP": 100 * iop, "mIoU": 100 * iou}


def paired_difference(ours: list[dict], others: list[dict], metric: str, seed: int = 42,
                      draws: int = 10_000) -> tuple[float, float, float]:
    """Mean difference on the same questions with a 95 % bootstrap interval.

    Videos are resampled, not questions, because questions about one video are not independent.
    """
    import numpy as np

    other = {r["qid"]: r for r in others}
    if {r["qid"] for r in ours} != set(other):
        raise ValueError("both runs must contain the same questions")
    by_video: dict[str, list[float]] = {}
    for r in ours:
        diff = outcomes(r)[metric] - outcomes(other[r["qid"]])[metric]
        by_video.setdefault(r["qid"].rsplit("_", 1)[0], []).append(diff)
    sums = np.array([sum(v) for v in by_video.values()])
    counts = np.array([len(v) for v in by_video.values()])
    pick = np.random.default_rng(seed).integers(0, len(sums), (draws, len(sums)))
    low, high = np.percentile(sums[pick].sum(1) / counts[pick].sum(1), [2.5, 97.5])
    return float(sums.sum() / counts.sum()), float(low), float(high)


def estimate_cost(records: list[dict], prices: dict) -> float:
    """Dollar cost of the recorded tokens at the given hosted-API price."""
    return (sum(r["input_tokens"] for r in records) * prices["input_per_mtok"]
            + sum(r["output_tokens"] for r in records) * prices["output_per_mtok"]) / 1e6
