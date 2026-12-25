"""Dataset loaders. All three datasets become a list of `Sample`."""

from __future__ import annotations

import csv
import json
import random
from dataclasses import dataclass, field
from pathlib import Path

LETTERS = "ABCDE"


@dataclass(frozen=True)
class Sample:
    qid: str                 # "<video_id>_<question_id>", unique within a dataset
    video_id: str
    video_path: Path
    question: str
    options: list[str]
    answer: int              # index into options
    qtype: str               # CW, CH, TN, TC, TP, D*, or "ego"
    segments: list[list[float]] = field(default_factory=list)  # ground truth, seconds

    def prompt(self) -> str:
        opts = "\n".join(f"{LETTERS[i]}. {o}" for i, o in enumerate(self.options))
        return f"Question: {self.question}?\nOptions:\n{opts}"


def _csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_nextgqa(root: Path, split: str) -> list[Sample]:
    grounding = json.loads((root / "nextgqa" / f"gsub_{split}.json").read_text(encoding="utf-8"))
    out = []
    for r in _csv(root / "nextgqa" / f"{split}.csv"):
        vid = r["video_id"]
        segments = grounding.get(vid, {}).get("location", {}).get(r["qid"])
        if not segments:
            continue
        options = [r[f"a{i}"] for i in range(5)]
        out.append(Sample(f"{vid}_{r['qid']}", vid, root / "videos" / "nextqa" / f"{vid}.mp4",
                          r["question"], options, options.index(r["answer"]), r["type"], segments))
    return out


def load_nextqa(root: Path, split: str, descriptive_only: bool = True) -> list[Sample]:
    """NExT-QA. By default only descriptive questions, which NExT-GQA does not contain."""
    out = []
    for r in _csv(root / "nextqa" / f"{split}.csv"):
        if descriptive_only and not r["type"].startswith("D"):
            continue
        vid = r["video"]
        out.append(Sample(f"{vid}_{r['qid']}", vid, root / "videos" / "nextqa" / f"{vid}.mp4",
                          r["question"], [r[f"a{i}"] for i in range(5)], int(r["answer"]), r["type"]))
    return out


def load_egoschema(root: Path, split: str = "subset") -> list[Sample]:
    """The 500 questions with public answers; `split` is ignored."""
    folder = root / "egoschema"
    answers = json.loads((folder / "subset_answers.json").read_text(encoding="utf-8"))
    questions = json.loads((folder / "questions.json").read_text(encoding="utf-8"))
    return [Sample(q["q_uid"], q["q_uid"], root / "videos" / "egoschema" / f"{q['q_uid']}.mp4",
                   q["question"].rstrip("?"), [q[f"option {i}"] for i in range(5)],
                   int(answers[q["q_uid"]]), "ego")
            for q in questions if q["q_uid"] in answers]


LOADERS = {"nextgqa": load_nextgqa, "nextqa": load_nextqa, "egoschema": load_egoschema}


def load_samples(dataset: str, root: Path, split: str, n: int | None = None, seed: int = 42,
                 qtypes: list[str] | None = None, holdout_from: int | None = None) -> list[Sample]:
    """Load a split, optionally only some question types and cut to a fixed random subset
    (same n, seed and qtypes = same questions).

    holdout_from=k leaves out every video of the k-question subset. Settings are chosen on that subset,
    so the rest can check whether they also work on videos that were never looked at.
    """
    samples = sorted(LOADERS[dataset](root, split), key=lambda s: s.qid)
    if qtypes:
        samples = [s for s in samples if s.qtype in qtypes]
    if holdout_from:
        used = {s.video_path for s in random.Random(seed).sample(samples, holdout_from)}
        samples = [s for s in samples if s.video_path not in used]
    if n is not None and n < len(samples):
        samples = sorted(random.Random(seed).sample(samples, n), key=lambda s: s.qid)
    return samples
