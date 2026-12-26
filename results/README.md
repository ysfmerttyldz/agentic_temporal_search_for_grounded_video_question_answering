# Results

`summary.csv` has one row per finished run, made with `scripts/summarize_runs.py`. All rows so far are NExT-GQA `val`,
before/after questions. They are development results; the final numbers will come from `test`.

- 200 questions: held-out questions, on videos that were not used to choose any setting.
- 100 questions: the tuning questions. The settings of the scan agent were chosen on them, so its row is optimistic.
- Columns with `(5 s)` compare all methods with evidence spans of the same length, 5 seconds.
- `images`: frames sent to the model per question. `seconds`: time per question on one RTX 3060 (12 GB).

| Run name | Method |
|---|---|
| `scan` | scan agent |
| `baseline` | single pass, 32 frames |
| `baseline_dense_1fps` | single pass, whole video at one frame per second |
| `agent_no_planner` | fixed-step search |
| `agent` | fixed steps, then a planner |
| `agent_planner_only` | planner only |

Runs from before the correction of 26 December are left out. Interpretation and confidence intervals:
[notes/bulgular.md](../notes/bulgular.md) (Turkish).

## Raw files (`raw/`)

Copies of the finished runs with the real model, one line per question. Videos are not included.

- `raw/runs/<run>/`: `config.yaml` (settings), `preds.jsonl` (answers and spans), `traces.jsonl` (every step), `metrics.json`
- `raw/evidence/`: answers of the evidence test
- `raw/judges/`: comparison of the ways to pick the evidence span
- `raw/explore/`: clip scores and close looks used to choose the scan agent's settings

**Careful with old runs.** Baseline runs that are not in `summary.csv` were scored before the correction of 26 December:
spans written as `[1.4 - 4.2]` were counted as missing and some right answers as wrong, so their `metrics.json` is too low.
Runs with 10 or 30 questions are pilots.
