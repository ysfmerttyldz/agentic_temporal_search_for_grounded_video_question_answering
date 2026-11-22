# TODO

Six-week plan. Owners are a suggestion: **YM** = Yusuf Mert, **YB** = Yavuz Bahadır.

## Week 0 – Setup

- [x] Repo, folder structure, `.gitignore`
- [x] `scripts/download_data.py`
- [x] Annotations: NExT-QA, NExT-GQA, EgoSchema
- [x] EgoSchema 500-subset videos
- [ ] NExT-QA val/test videos (1570, also covers NExT-GQA) – downloading

## Week 1 – Data pipeline + proposal

- [ ] One-page proposal (both)
- [ ] `src/data/`: loaders for the 3 datasets → common `Sample(qid, video_path, question, options, answer, qtype, gt_segments)` (YM)
- [ ] Fixed, seeded eval splits: NExT-GQA dev (300 from val), NExT-GQA test (1000), NExT-QA test descriptive, EgoSchema 500 (YM)
- [ ] `src/video/frames.py`: frames at given timestamps / uniform N frames (YM)
- [ ] `scripts/precompute_embeddings.py`: SigLIP features at 1 fps for all videos, cached on disk (YM)
- [ ] `src/models/`: common `generate(prompt, images)` interface, local Qwen2.5-VL backend; check memory and speed on the RTX 3060 (YB)
- [ ] Response cache keyed by (video, frames, prompt) (YB)

## Week 2 – Baseline

- [ ] `src/baselines/single_pass.py`: same VLM, 8 / 16 / 32 uniform frames (YB)
- [ ] `src/eval/metrics.py`: Acc, per-type Acc, mIoP, IoP@0.5, mIoU, IoU@0.5, Acc@GQA; cross-check against the official NExT-GQA eval (YM)
- [ ] Run format: `results/runs/<run_id>/{config.yaml, preds.jsonl, metrics.json}` (both)
- [ ] Baseline results on all eval splits
- [ ] Time/memory profile on 50 questions → decide 7B-AWQ vs 3B

## Weeks 3–4 – Agent

- [ ] `src/agent/tools.py`: `search`, `zoom`, `caption` (YM: search/zoom, YB: caption)
- [ ] `src/agent/loop.py`: planner, tool-call parsing, stopping rule (confidence / same answer twice / budget) (YB)
- [ ] `src/agent/prompts.py` (YB)
- [ ] Trace logging: every step, tool call and frame to `traces.jsonl` (both)
- [ ] Agent v1 runs end-to-end on NExT-GQA dev — **end of week 3**
- [ ] Grounding: evidence frames → `[t0, t1]`; compare (a) span of evidence frames, (b) LLM-predicted span, (c) SigLIP similarity around evidence (both)
- [ ] Optional `detect(object)` tool (Grounding DINO / YOLO-World)
- [ ] Prompt tuning on dev only → agent v2 beats baseline on dev — **end of week 4**

## Week 5 – Evaluation

- [ ] Final runs on test splits (baseline + agent)
- [ ] Ablations: no `search` (uniform only), no self-check, frame budget vs accuracy curve, VLM size (3B vs 7B)
- [ ] Local vs API model comparison (same agent, different backend)
- [ ] Error analysis: right answer / wrong grounding, wrong answer / right grounding, failure categories
- [ ] Figures in `figures/`

## Week 6 – Delivery

- [ ] Report, 6–8 pages
- [ ] Demo: step-by-step trace viewer (question → searched moments → answer + segment)
- [ ] Slides and presentation
- [ ] Individual contribution statements
- [ ] README: final results table, reproduction commands
