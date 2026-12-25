# Research notes

What we read before running experiments (25 December 2026) and what it changed. Numbers were read from the papers themselves, unless marked otherwise.

## Published results on NExT-GQA

| Method | Model | Training-free | Acc@GQA | mIoP | mIoU | Source |
|---|---|---|---|---|---|---|
| Human | – | – | 82.1 | 72.1 | 61.2 | NExT-GQA |
| FrozenBiLM NG+ | 890M | no | 17.5 | 24.2 | 9.6 | VideoMind, Table 4 |
| SeViLA | 4B | no | 16.6 | 29.5 | 21.7 | VideoMind, Table 4 |
| LLoVi | GPT-4 | yes | 24.3 | 37.3 | 20.0 | VideoMind, Table 4 |
| VideoMind | 7B | no | 28.2 | 39.0 | 31.4 | VideoMind, Table 4 |
| MUPA | 7B | no | 30.3 | 41.4 | 33.4 | MUPA, Table 1 |
| DiffGround | GPT-4o | yes | 35.0 | 42.7 | 25.5 | DiffGround, Table 2 |
| **DiffGround** | **Qwen2.5-VL-7B** | **yes** | **23.7** | **31.7** | **14.8** | DiffGround, Table 8 |
| DiffGround | Qwen3-VL-8B | yes | 19.9 | 28.0 | 15.5 | DiffGround, Table 8 |

The bold row is the closest reference for us: same model family, no training. It uses the full test split, so compare with our subset numbers with care. DiffGround cites 26.8 for LLoVi, VideoMind 24.3.

## Our own check of the annotations

Test split: median video 32 s, median evidence segment 4.1 s (15 % of the video). **Always predicting the middle second of the video already gives IoP@0.5 = 24.0 but mIoU = 3.8.** IoP rewards short guesses, so we never report it alone.

## Findings and design decisions

| Finding | Decision |
|---|---|
| Self-reported confidence does not follow the evidence: the median stayed at 0.9 with a third of the frames (Ortiz, NExT-QA, Gemini 2.0 Flash). Token confidence is not always better: it depends on model and benchmark (Dang et al.; Ortiz also saw little change) | Stop on the probability of the option letter, choose the threshold on val, and test self-reported confidence as the ablation `verbal_confidence` |
| Small open models often output generic frame ranges such as "1, 2" regardless of the video (DiffGround, appendix 8) | Do not trust generated segments. Collect candidates from tools and judge each with P(Yes) (`no_segment_scoring` is the ablation) |
| VideoMind and MUPA score candidate segments with sigmoid(L_yes − L_no) on a clip widened by 50 % | Same scoring without their LoRA training. This is our adaptation, its benefit is not guaranteed |
| Question + action description retrieves better than either alone, and SigLIP2 beats SigLIP and CLIP (DiffGround, Tables 4 and 6) | `search` adds both embeddings and uses SigLIP2 |
| IoP can be gamed by very short segments, so DiffGround adds Acc@GQA with IoU ≥ 0.3 | We report `Acc@GQA_IoU` too |
| Language shortcuts explain much of the QA accuracy (NExT-GQA) | Control method `blind`: the same model without any frame |
| Agents gain little on short videos: 66.3 vs 67.4 % under five minutes at equal token cost, but a clear gain on long videos (SAVE) | Expect a small gain in plain accuracy on 40-second videos. Our claim is about **grounding**. EgoSchema (3 min) is the optional second test |
| Iterative search saturates after about 3 rounds (VideoAgent, EgoSchema) | 5 steps are enough |

## How we differ

VideoAgent does not return an evidence segment. VideoMind and MUPA train role-specific adapters. DiffGround is training-free but uses a fixed two-call pipeline without a loop. We combine an iterative loop, tools and evidence judging **without training, with one 7B model on one 12 GB GPU**.

## Requirements of the course

| Requirement | Where |
|---|---|
| Visual input | NExT-GQA videos |
| At least two steps and a clear stopping rule | `src/agent/loop.py` |
| Tool or verifier beyond the base model | SigLIP2 search, zoom, verifier |
| Single-pass baseline on the same data | `baseline`, same model and same maximum of 32 frames |
| Quantitative metric on a labelled test set | Official NExT-GQA metrics |
| Ablations, API cost, no hard-coded keys | Notebook sections 7, 8 and 1 |

## Sources

- Xiao et al., *Can I Trust Your Answer? Visually Grounded Video Question Answering* (NExT-GQA), CVPR 2024, [arXiv 2309.01327](https://arxiv.org/abs/2309.01327)
- Wang et al., *VideoAgent*, [arXiv 2403.10517](https://arxiv.org/abs/2403.10517)
- *VideoMind: A Chain-of-LoRA Agent*, [arXiv 2503.13444](https://arxiv.org/abs/2503.13444)
- *MUPA: Towards Multi-Path Agentic Reasoning for Grounded Video Question Answering*, [arXiv 2506.18071](https://arxiv.org/abs/2506.18071)
- Lee et al., *DiffGround: Semantic Difference-Guided Zero-Shot Video Question Grounding*, [arXiv 2610.25570](https://arxiv.org/abs/2610.25570)
- Wilk et al., *SAVE: Less is More in Agentic Video Reasoning*, [arXiv 2611.15079](https://arxiv.org/abs/2611.15079)
- Ortiz, *Explicit Abstention Knobs for Predictable Reliability in Video Question Answering*, [arXiv 2601.00138](https://arxiv.org/abs/2601.00138)
- Dang et al., *Instinct vs. Reflection*, [arXiv 2604.17274](https://arxiv.org/abs/2604.17274)
