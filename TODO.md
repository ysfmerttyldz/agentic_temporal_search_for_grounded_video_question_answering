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

- [x] Main method chosen on val: the scan agent. It beats the baseline in Acc@GQA on 200 held-out questions, see [notes/bulgular.md](notes/bulgular.md)

## 1. Experiments still to run (26-28 December, one queue, about 40 hours)

- [x] 26 Dec: loops compared on 300 questions, `duel` when unsure chosen by the rule in the notes, **design frozen**
- [ ] `scan_no_event` and `uniform_8` on the tuning questions
- [ ] **Main comparison:** baseline, scan agent, whole video at 1 fps on all 1449 before/after questions of `test`
- [ ] **Equal budget:** baseline with 96 frames on 500 of these questions, against the scan agent (105 frames on average on val)
- [ ] **Fewer clips:** `adaptive_96` from the stored scan run on test, no GPU: `scripts/replay_adaptive.py`
- [ ] **Second dataset:** EgoSchema, 200 questions: blind, baseline, whole video, scan agent; accuracy only, it has no evidence labels
- [ ] On 300 `test` questions: blind, 8 / 16 / SigLIP / oracle frames, scan without the event, evidence test

After the freeze, no file in `src/agent` and no setting of the scan agent changes, and nothing is chosen on `test`.

## 2. Writing (27-31 December)

- [ ] 27-28 Dec: scan agent and evidence test in the notebook; cost table
- [ ] 28-29 Dec: figures, at least two solved and two failed examples with frames and timeline
- [ ] 28-29 Dec: error analysis: right answer with wrong evidence and the reverse (both)
- [ ] 29-31 Dec: report

## Report checklist

- [ ] Baseline explained in as much detail as the agent (prompt, frames, output format)
- [ ] Settings table: number of questions and videos per dataset, model, frames, thresholds, hardware
- [ ] Comparison across datasets uses the same metric (accuracy) and the same methods
- [ ] Sample sizes and confidence intervals next to every main result
- [ ] Efficiency next to accuracy for every method: images sent, tokens, seconds, GPU memory; whole video vs agent by video length
- [ ] Discussion: why it works, where it fails, what the ablations show, limitations, cost

## 3. Delivery (31 December – 3 January, 3 January is the reserve day)

- [ ] Notebook: restart and run all with the real model, keep the outputs, check that no key is visible
- [ ] Decide how the notebook reaches `src/`: public repo or a zip with the whole repo
- [ ] Report: no red `\todo` left, at most 6 pages without references
- [ ] Author contribution statement, written by each author, and AI use statement (Claude Code, OpenAI Codex)
- [ ] 2-minute video, see [video/README.md](video/README.md)
- [ ] README: final results table
