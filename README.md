# Agentic Temporal Search for Grounded Video Question Answering

AID 401 – Agentic Systems for Computer Vision · Course project

**Team:** Yusuf Mert Yıldız · Yavuz Bahadır Taşkıran

## Idea

A single-pass VLM looks at a handful of uniformly sampled frames and answers. That often misses the moment the question is about, and it says nothing about *where* in the video the evidence is.

We build an agent that **searches the video over time**: it takes a coarse look, decides which moments to inspect, retrieves and zooms into them with tools, checks whether it has enough evidence, and stops. Besides the answer, it returns the **temporal segment** it relied on, so we can measure whether it was right for the right reason.

```
Question + 5 options
  │
  ├─► Coarse look: 8 uniform frames → VLM captions
  │
  └─► LLM planner loop (max 5 steps / 32 frames)
        │  tools:
        │   • search(text)            → SigLIP top-k timestamps
        │   • zoom(t0, t1, n)         → dense sampling inside a segment
        │   • caption(frames, query)  → focused VLM description
        │   • detect(object)          → (optional) open-vocabulary detector
        │
        ├─ stop: high confidence  OR  same answer twice  OR  budget exhausted
        ▼
  Answer  +  evidence segment [t0, t1]
```

## Datasets

| Dataset | What it tests | Our split |
|---|---|---|
| [NExT-QA](https://github.com/doc-doc/NExT-QA) | Causal / temporal / descriptive multiple-choice QA | test, descriptive questions |
| [NExT-GQA](https://github.com/doc-doc/NExT-GQA) | QA **and** temporal grounding of the evidence | val (dev), test (main results) |
| [EgoSchema](https://github.com/egoschema/EgoSchema) | Long (3 min) egocentric video reasoning | public 500-question subset |

See [data/README.md](data/README.md) for layout, statistics and licences. Data is not stored in this repo.

## Metrics

- **QA:** accuracy (overall and per question type)
- **Grounding (NExT-GQA):** mIoP, IoP@0.5, mIoU, IoU@0.5, **Acc@GQA** (correct answer *and* IoP ≥ 0.5)
- **Efficiency:** frames inspected, model calls and wall-clock time per question

**Baseline:** the same VLM, single pass, 8 / 16 / 32 uniformly sampled frames.

## Models

Everything runs locally on a single 12 GB GPU:

- **VLM + planner:** Qwen2.5-VL-7B-AWQ (falls back to Qwen2.5-VL-3B)
- **Frame retrieval:** SigLIP

Model wrappers share one interface, so API models can be plugged in for a final comparison.

## Repository layout

```
configs/      experiment configs (YAML)
data/         datasets (git-ignored, see data/README.md)
figures/      plots for the report and slides
results/      runs/<run_id>/{config, preds, traces, metrics} (git-ignored except summaries)
scripts/      entry points: download, precompute, run, evaluate, plot
src/
  data/       dataset loaders → common Sample format
  video/      frame extraction, SigLIP embedding index
  models/     VLM / LLM wrappers (local or API backend)
  agent/      tools, planner loop, prompts
  baselines/  single-pass VLM baseline
  eval/       QA and grounding metrics
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (source .venv/bin/activate on Linux/macOS)
pip install -r requirements.txt

python scripts/download_data.py --annotations
python scripts/download_data.py --nextqa-videos                    # ~6.6 GB
python scripts/download_data.py --egoschema-videos --subset-only   # ~10 GB
```

## Status

Work plan and progress: [TODO.md](TODO.md)
