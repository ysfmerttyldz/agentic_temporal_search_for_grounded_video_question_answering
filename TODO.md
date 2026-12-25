# TODO

**Deadline: 3 January 2027, 23:59.** Owners are a suggestion: **YM** = Yusuf Mert, **YB** = Yavuz Bahadır.

The submission announcement replaces the project brief where they differ: the report is **6 pages maximum** (not 6–8) and a **2-minute video** is required.

## Done

- [x] Repo, folder structure, download script
- [x] All annotations and videos downloaded (NExT-QA / NExT-GQA val + test, EgoSchema 500)
- [x] Loaders, frame extraction, SigLIP retriever, VLM wrapper, baseline, agent loop, metrics, cost estimate
- [x] Metrics cross-checked against the official NExT-GQA script
- [x] Notebook runs top to bottom with the mock backend
- [x] Literature review and design update, see [docs/RESEARCH.md](docs/RESEARCH.md)
- [x] Report skeleton (the report is written last, after the results) in ICLR 2027 style

- [x] Real model runs on the 12 GB GPU; loading and memory fixed; pilots on 10 and 30 val questions
- [x] Focus narrowed to before/after questions (25 December); `follow` tool added

## 1. First real run (26–27 December)

- [ ] Compare `follow`, the general agent and the baseline on 100 before/after val questions
- [ ] Run `uniform_16`, `siglip_16`, `oracle_16` and `no_planner` on the same val questions
- [ ] Read the traces (YB) and fix the number of test questions from the measured time
- [ ] Fix prompts on **val only** (both)

## 2. Final runs (28–30 December)

- [ ] Freeze config, set the notebook to the `test` split
- [ ] Blind, baseline and its three variants, agent and all ablations on the same test questions (YM)
- [ ] **Required second dataset:** EgoSchema (3-minute videos), same three methods, same model, same frame budget; accuracy only, it has no evidence labels
- [ ] Third dataset if time allows: NExT-QA descriptive questions
- [ ] Figures: at least two solved and two failed examples with frames and timeline
- [ ] Error analysis: right answer with wrong evidence and the reverse (both)

## Report checklist

- [ ] Baseline explained in as much detail as the agent (prompt, frames, output format)
- [ ] Settings table: number of questions and videos per dataset, model, frames, thresholds, hardware
- [ ] Comparison across datasets uses the same metric (accuracy) and the same methods
- [ ] Sample sizes and confidence intervals next to every main result
- [ ] Efficiency next to accuracy for every method: images sent, tokens, seconds, GPU memory; whole video vs agent by video length
- [ ] Discussion: why it works, where it fails, what the ablations show, limitations, cost

## 3. Delivery (31 December – 3 January)

- [ ] Notebook: restart and run all with the real model, keep the outputs, check that no key is visible
- [ ] Decide how the notebook reaches `src/`: public repo or a zip with the whole repo
- [ ] Report: no red `\todo` left, at most 6 pages without references
- [ ] Author contribution statement, written by each author, and AI use statement
- [ ] 2-minute video, see [video/README.md](video/README.md)
- [ ] README: final results table
