# Evaluation results (QLScout essay)

Snapshot of 2026-12-03, produced by the Kaggle runs and `experiments/report.py`.

- `report_results.json`: output of `python -m qlscout.experiments.report` (all tables of Chapter 4 of the essay except the extras).
- `report_extras.json`: QLScout+Agent (B12) and B12b on D-QLC / D-test-J60, constraint ablations (G5), LLM-role
  ablations, budget runs with the LLM.
- `phase0_report.json`: Phase 0 pre-flight acceptance report (produced by the Kaggle orchestration scripts, not included in this release).
- `kaggle_units.json`: every unit of every harvested Kaggle job (job, code version, run, CVE, status, Success, seconds).
- `g3_units.json`: generalization units (X2a / X2b / X2c) with their per-run results. The `w2-*` jobs are the first,
  preliminary G3 run; the `w9-*` jobs are the rerun with the corrected renaming and release choice (in progress).
