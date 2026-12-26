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
[notes/bulgular.md](../notes/bulgular.md) (Turkish). The answers to the single questions are not in the repository.
