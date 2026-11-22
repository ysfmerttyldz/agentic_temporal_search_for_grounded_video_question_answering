# Data

Everything in this folder except this README is git-ignored. Recreate it with:

```bash
pip install remotezip pandas
python scripts/download_data.py --annotations
python scripts/download_data.py --nextqa-videos
python scripts/download_data.py --egoschema-videos --subset-only   # ~10.6 GB
```

## Layout

```
data/
├── nextqa/       train.csv, val.csv, test.csv, map_vid_vidorID.json
├── nextgqa/      val.csv, test.csv (+ train.csv),
│                 gsub_{val,test}.json        # ground-truth temporal segments (seconds)
│                 frame2time_{val,test}.json, upbd_{val,test}.json, map_vid_vidorID.json
├── egoschema/    questions.json (5031), subset_answers.json (500 public answers), uid_to_ego4d.json
└── videos/
    ├── nextqa/     <video_id>.mp4   # 1570 videos = NExT-QA val (570) + test (1000)
    └── egoschema/  <q_uid>.mp4      # 3-min egocentric clips
```

## Statistics

| Split | Questions | Videos | Notes |
|---|---|---|---|
| NExT-QA train | 34,132 | 3,870 | annotations only, no videos downloaded (no training planned) |
| NExT-QA val | 4,996 | 570 | C 2607 / T 1612 / D 777 |
| NExT-QA test | 8,564 | 1,000 | C 4502 / T 2657 / D 1405 |
| NExT-GQA val | 3,358 | 567 | causal + temporal only, with grounding segments |
| NExT-GQA test | 5,553 | 990 | causal + temporal only, with grounding segments |
| EgoSchema full | 5,031 | 5,031 | answers hidden (evaluation server) |
| EgoSchema subset | 500 | 500 | public answers, our local test set |

NExT-GQA val/test videos are a subset of the NExT-QA val/test videos, so one video folder serves both.

## Sources and licences

- NExT-QA: https://github.com/doc-doc/NExT-QA (MIT). Videos come from VidOR / YFCC100M (research use).
- NExT-GQA: https://github.com/doc-doc/NExT-GQA (MIT).
- EgoSchema: https://github.com/egoschema/EgoSchema. Clips are derived from Ego4D, so the Ego4D licence terms apply.
- Video mirrors: https://huggingface.co/datasets/lmms-lab/NExTQA and https://huggingface.co/datasets/lmms-lab/egoschema
