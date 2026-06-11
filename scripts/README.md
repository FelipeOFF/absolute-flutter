# scripts/ — keeping the skill's trigger description honest

The `description` in `skills/absolute-flutter/SKILL.md` is the **only** thing
Claude reads to decide whether to consult this skill. If it drifts — too narrow
and the skill never fires; too broad and it fires on CI configs and translation
tasks — the skill stops being useful. These tools catch that.

Run them **whenever you change the skill**: reworded the description, added a
concern/reference, broadened or narrowed scope.

## Files

| File | What it does |
|---|---|
| [`../evals/trigger-eval.json`](../evals/trigger-eval.json) | 20 realistic queries (10 should-trigger, 10 near-miss should-not) the description is graded against. Extend it as the skill grows. |
| `validate_description.py` | Self-contained PASS/FAIL check. No external plugin needed. |
| `optimize_description.sh` | Prefers the full skill-creator optimization loop; falls back to the validator. |

## Quick check (no dependencies beyond the `claude` CLI)

```bash
python3 scripts/validate_description.py
```

It extracts the current description from `SKILL.md`, runs each eval query through
`claude -p` as a YES/NO trigger judge (3 runs, majority vote), and prints recall
(should-trigger caught), specificity (should-not ignored), and overall accuracy.
Exit code is non-zero if accuracy falls below `--threshold` (default `0.8`), so it
can gate a release in CI.

Useful flags: `--model`, `--runs`, `--workers`, `--threshold`, `--eval-set`,
`--skill-path`.

## Full optimization (proposes a better description)

```bash
scripts/optimize_description.sh
```

If the [skill-creator](https://github.com/anthropics) plugin is installed, this
delegates to its `run_loop.py`, which splits the eval set into train/test,
evaluates the current description, and iterates on candidate rewrites — selecting
the winner by **held-out test score** to avoid overfitting. Apply the resulting
`best_description` back into `SKILL.md`.

If the plugin is not installed, the script falls back to `validate_description.py`
(a check only — it won't rewrite the description).

Override the model or iteration count via env vars:

```bash
MODEL=claude-opus-4-8 MAX_ITER=5 scripts/optimize_description.sh
```

## Extending the eval set

When you add a concern or a new command, add a couple of matching should-trigger
queries and a tricky near-miss should-not query to `evals/trigger-eval.json`.
The near-misses are the valuable ones — queries that share a keyword with the
skill but actually need something else.
