# Evaluation results (QLScout essay)

Final snapshot of 2026-12-03 (all Kaggle jobs harvested), produced by the Kaggle runs and `experiments/report.py`.

- `report_results.json`: output of `python -m qlscout.experiments.report` (all tables of Chapter 4 of the essay except the extras).
- `report_extras.json`: output of `python -m qlscout.experiments.report_extras`: QLScout+Agent (B12) and B12b on
  D-QLC / D-test-J60, constraint ablations (G5), LLM-role ablations, budget runs with the LLM.
- `phase0_report.json`: Phase 0 pre-flight acceptance report (produced by the Kaggle orchestration scripts, not included in this release).
- `kaggle_units.json`: every unit of every harvested Kaggle job (job, code version, run, CVE, status, Success, seconds).
- `g3_units.json`: generalization units (X2a / X2b / X2c) with their per-run results as scored on Kaggle. The `w2-*`
  jobs are the first G3 run (its X2c rows are used in the essay); the `w9-*` jobs are the second run with the corrected
  renaming and release choice (X2a / X2b of the essay).
- `g3_final.json`: Table 4.8 of the essay (`python -m qlscout.experiments.g3_report`): orig_success from the local
  scoring, Python X2a rescored locally with the corrected class ranges, QLScout split by H6.
- `stats.json`: every statistical test and confidence interval of the paper and of the revised essay
  (`python -m qlscout.experiments.stats_report`): exact McNemar with Holm correction on paired Java outcomes, Wilson
  95% intervals, Fisher tests for Python and H6, the check of the LLM-role corollary, the ablations and the split by
  CVE year. Computed from `kaggle_units.json`, `report_results.json`, `g3_final.json` and QLCoder's published results.
