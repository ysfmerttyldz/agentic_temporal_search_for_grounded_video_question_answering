"""Download NExT-QA, NExT-GQA and EgoSchema into data/.

Annotations come from the official GitHub repos; videos come from the
lmms-lab mirrors on Hugging Face. Videos are pulled out of the remote zip
archives one by one with HTTP range requests (remotezip), so the full
zip never has to sit on disk. Re-running skips files that are already
complete, so the script is safe to resume.

Usage:
    python scripts/download_data.py --annotations
    python scripts/download_data.py --nextqa-videos
    python scripts/download_data.py --egoschema-videos --subset-only [--max 100]
    python scripts/download_data.py --all
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = (ROOT / os.environ.get("AID401_DATA", "data")).resolve()

RAW = "https://raw.githubusercontent.com/{repo}/HEAD/{path}"
HF = "https://huggingface.co/datasets/{repo}/resolve/main/{path}"

ANNOTATIONS = {
    "nextqa": (
        "doc-doc/NExT-QA",
        "dataset/nextqa",
        ["train.csv", "val.csv", "test.csv", "map_vid_vidorID.json"],
    ),
    "nextgqa": (
        "doc-doc/NExT-GQA",
        "datasets/nextgqa",
        [
            "README.md",
            "train.csv",
            "val.csv",
            "test.csv",
            "gsub_val.json",
            "gsub_test.json",
            "frame2time_val.json",
            "frame2time_test.json",
            "upbd_val.json",
            "upbd_test.json",
            "map_vid_vidorID.json",
        ],
    ),
    "egoschema": (
        "egoschema/EgoSchema",
        "",
        ["questions.json", "subset_answers.json", "uid_to_ego4d.json"],
    ),
}

# NExT-QA val (570) + test (1000) videos; NExT-GQA val/test are a subset.
NEXTQA_ZIP = ("lmms-lab/NExTQA", ["videos.zip"])
EGOSCHEMA_ZIPS = ("lmms-lab/egoschema", [f"videos_chunked_0{i}.zip" for i in range(1, 6)])


def fetch(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  skip {dest.relative_to(DATA)}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "dataset-downloader"})
    with urllib.request.urlopen(req) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    tmp.replace(dest)
    print(f"  ok   {dest.relative_to(DATA)} ({dest.stat().st_size / 1e6:.2f} MB)")


def download_annotations() -> None:
    for name, (repo, folder, files) in ANNOTATIONS.items():
        print(f"[annotations] {name}")
        for fn in files:
            path = f"{folder}/{fn}" if folder else fn
            fetch(RAW.format(repo=repo, path=path), DATA / name / fn)


def extract_remote(repo: str, zip_names: list[str], out_dir: Path,
                   keep: set[str] | None = None, limit: int | None = None) -> None:
    from remotezip import RemoteZip  # pip install remotezip

    out_dir.mkdir(parents=True, exist_ok=True)
    done = 0
    for zn in zip_names:
        with RemoteZip(HF.format(repo=repo, path=zn)) as z:
            members = [m for m in z.infolist() if not m.is_dir() and m.filename.endswith(".mp4")]
            if keep is not None:
                members = [m for m in members if Path(m.filename).stem in keep]
            print(f"[videos] {repo}/{zn}: {len(members)} files to check")
            for i, m in enumerate(members, 1):
                if limit is not None and done >= limit:
                    return
                dest = out_dir / Path(m.filename).name
                if dest.exists() and dest.stat().st_size == m.file_size:
                    done += 1
                    continue
                tmp = dest.with_suffix(".mp4.part")
                with z.open(m) as src, open(tmp, "wb") as f:
                    shutil.copyfileobj(src, f, length=1 << 20)
                tmp.replace(dest)
                done += 1
                if i % 50 == 0 or i == len(members):
                    print(f"  {i}/{len(members)} {dest.name}", flush=True)
    absent = {v for v in keep or () if not (out_dir / f"{v}.mp4").exists()}
    if absent:
        raise RuntimeError(f"{len(absent)} videos are not in the archives, e.g. {sorted(absent)[:3]}")


def download_nextqa_videos() -> None:
    repo, zips = NEXTQA_ZIP
    extract_remote(repo, zips, DATA / "videos" / "nextqa")


def download_egoschema_videos(subset_only: bool, limit: int | None) -> None:
    keep = None
    if subset_only:
        answers = DATA / "egoschema" / "subset_answers.json"
        if not answers.exists():
            download_annotations()
        keep = set(json.loads(answers.read_text(encoding="utf-8")).keys())
    repo, zips = EGOSCHEMA_ZIPS
    extract_remote(repo, zips, DATA / "videos" / "egoschema", keep=keep, limit=limit)


def ensure_videos(dataset: str, video_ids: set[str]) -> None:
    """Download only the given videos, skipping those already on disk (used by the notebook)."""
    folder = "egoschema" if dataset == "egoschema" else "nextqa"
    out_dir = DATA / "videos" / folder
    missing = {v for v in video_ids if not (out_dir / f"{v}.mp4").exists()}
    if missing:
        repo, zips = EGOSCHEMA_ZIPS if dataset == "egoschema" else NEXTQA_ZIP
        extract_remote(repo, zips, out_dir, keep=missing)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--annotations", action="store_true")
    p.add_argument("--nextqa-videos", action="store_true", help="NExT-QA/NExT-GQA val+test videos (~6.6 GB)")
    p.add_argument("--egoschema-videos", action="store_true")
    p.add_argument("--subset-only", action="store_true", help="EgoSchema: only the 500-question public subset (~10.6 GB)")
    p.add_argument("--max", type=int, default=None, help="EgoSchema: stop after N videos")
    p.add_argument("--all", action="store_true", help="annotations + NExT videos + EgoSchema subset")
    a = p.parse_args()

    if not any([a.annotations, a.nextqa_videos, a.egoschema_videos, a.all]):
        p.print_help()
        return 1
    if a.annotations or a.all:
        download_annotations()
    if a.nextqa_videos or a.all:
        download_nextqa_videos()
    if a.egoschema_videos or a.all:
        download_egoschema_videos(subset_only=a.subset_only or a.all, limit=a.max)
    return 0


if __name__ == "__main__":
    sys.exit(main())
