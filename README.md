# Agentic Temporal Search for Grounded Video Question Answering

AID 401 – Agentic Systems for Computer Vision · Course project

**Team:** Yusuf Mert Yıldız · Yavuz Bahadır Taşkıran

## Idea

We focus on **before/after questions**: *"What did the boy do **after** he sat down?"* They need two steps: find the named event, then look at the time next to it.

**Research question:** does an agent that first finds the event and then looks next to it ground its answers better than a single-pass VLM?

A single-pass VLM looks at a handful of uniformly sampled frames and answers. That often misses the moment the question is about, and it says nothing about *where* in the video the evidence is.

We build an agent that **searches the video over time**: it takes a coarse look, decides which moments to inspect, retrieves and zooms into them with tools, checks whether it has enough evidence, and stops. Besides the answer, it returns the **temporal segment** it relied on, so we can measure whether it was right for the right reason.

```
Question + 5 options
  │
  ├─► Coarse look: 8 uniform frames → observer notes
  │
  ├─► First steps: find the event, look right after / before it, verify
  │     └─ stop if the answer is confident and the event was clearly visible
  │
  └─► Otherwise the planner loop (max 5 steps / 32 frames)
        │  actions:
        │   • follow(event)  → find the event, look right after / before it
        │   • search(query)  → SigLIP2 top-k timestamps
        │   • zoom(t0, t1)   → dense sampling inside a segment
        │   • answer         → verifier re-checks the evidence frames
        │
        ├─ stop: verifier confident  OR  same answer twice in a row  OR  budget used up
        ▼
  Judge candidate segments → Answer  +  evidence segment [t0, t1]
```

## Datasets

The main experiment uses the before/after questions of NExT-GQA (types TN and TP): 931 in val, 1449 in test. Only 93 of the test questions are "before" questions. EgoSchema is the second dataset: it checks accuracy on 3-minute videos. NExT-QA is an optional third.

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

**Baseline:** the same VLM, single pass, 32 uniformly sampled frames (the agent's maximum budget).

**Is an agent needed at all?** Further comparisons separate retrieval, fixed steps and planning:

| Method | What it shows |
|---|---|
| `dense_1fps` | The VLM sees the whole video, one frame per second (at most 96 frames) |
| `uniform_8` | How much is lost with a very small budget? |
| `uniform_16` | A single pass with about as many frames as the agent really uses |
| `siglip_16` | Retrieval without an agent: the 16 frames most similar to the question |
| `scan` (method) | Yes/no question for every short clip, then test the most likely answers one by one |
| `planner_only` | The planner decides from the first step on |
| `no_planner` | A fixed pipeline: find the event, look next to it, verify |
| `oracle_16` | Upper bound: frames of the true evidence |

## Models

Everything runs locally on a single 12 GB GPU:

- **VLM, planner and verifier:** Qwen2.5-VL-7B, 4-bit bitsandbytes (smaller option: Qwen2.5-VL-3B)
- **Frame retrieval:** SigLIP2

Backends share one `generate(content)` call in `src/models/vlm.py`, so an API model can be added there.

## Repository layout

```
notebooks/    AID401_project.ipynb   deliverable 1: baseline, agent, metrics, ablations, API cost
report/       main.tex               deliverable 2: ICLR 2027 style, max 6 pages
video/        README.md              deliverable 3: storyboard of the 2-minute video
configs/      default.yaml           all settings, including ablations and API prices
scripts/      download_data.py, run.py
src/
  config.py       config loading, data path
  data/           dataset loaders → common Sample format
  video/          frame extraction, SigLIP retriever
  models/         VLM backends, token and time meter
  baselines/      single-pass VLM
  agent/          prompts and search loop
  eval/           QA and grounding metrics, cost estimate
  runner.py       runs a method, saves predictions and traces, resumes after a stop
docs/         RESEARCH.md            literature, published numbers and design decisions
notes/        working notes in Turkish: decisions, experiment log, grading lessons
tests/        fast tests without dataset, GPU or model download
data/         datasets (git-ignored, see data/README.md)
results/      runs/<run_id>/{config.yaml, preds.jsonl, traces.jsonl, metrics.json} (git-ignored)
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (source .venv/bin/activate on Linux/macOS)
# install the CUDA build of torch first: https://pytorch.org/get-started/locally/
pip install -r requirements.txt

python scripts/download_data.py --annotations
python scripts/download_data.py --nextqa-videos                    # ~6.6 GB
python scripts/download_data.py --egoschema-videos --subset-only   # ~10 GB
```

If the data is in another folder, set `AID401_DATA` to its path. No API key is needed. Optional environment variables are listed in [.env.example](.env.example).

## Run

```bash
pytest                                                     # seconds, no GPU
python scripts/run.py --method agent --backend mock --n 3  # plumbing check on real videos

python scripts/run.py --method blind        # control without frames
python scripts/run.py --method baseline
python scripts/run.py --method baseline --ablation siglip_16
python scripts/run.py --method agent
python scripts/evidence_test.py --runs baseline agent_no_planner  # does the answer depend on the evidence?
python scripts/run.py --method agent --ablation no_search  # see configs/default.yaml for all
```

The notebook runs all of this in order. `AID401_N` sets the number of questions and `AID401_BACKEND=mock` checks the notebook without a GPU. **Mock numbers are meaningless and must never be reported.**

## Status

No results yet. Work plan and progress: [TODO.md](TODO.md)
