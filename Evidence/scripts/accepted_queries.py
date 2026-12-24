"""Recompute, from released files only, how the accepted Java queries of QLScout divide by barrier, and check the
opened SARIF paths of the reviewed cases.

Inputs (both extracted from the outputs of the final `main_llm` batch jobs; the job of each row is named):
  Evidence/data/accepted_queries.csv   one row per query accepted on D-QLC: barrier of the solution (`result.json`) and
                                       the two recall flags of the scorer (`gt.json`)
  Evidence/data/sarif_review.json      reported paths (file:line) of the 7 false accepts and of two Successes, with the
                                       changed callables of the case
Success is cross-checked against `kaggle_units.json` (last final outcome).

    python Evidence/scripts/accepted_queries.py   ->  Evidence/data/barrier_split.json
"""
from __future__ import annotations

import csv
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "code"))

from qlscout.experiments import stats_report as S  # noqa: E402

DATA = os.path.join(ROOT, "Evidence", "data")


def through(path: list, callables: list) -> bool:
    return any(f == g and a <= line <= b for f, line in path for _, g, a, b in callables)


def main() -> None:
    rows = list(csv.DictReader(open(os.path.join(DATA, "accepted_queries.csv"))))
    logged = S.units()["main_llm"]
    split = {k: {"accepted": 0, "correct": 0} for k in ("with_barrier", "without_barrier")}
    kinds = {"no_vulnerable_path_through_a_label": [], "fixed_version_still_reports_a_label": []}
    for r in rows:
        ok = r["vuln_recall_method"] == "True" and r["fixed_recall_method"] == "False"
        assert logged[r["cve"]]["job"] == r["job"] and S.ok(logged[r["cve"]]) == ok, r["cve"]
        cell = split["with_barrier" if r["barrier"] else "without_barrier"]
        cell["accepted"] += 1
        cell["correct"] += ok
        if not ok:
            kinds["fixed_version_still_reports_a_label" if r["vuln_recall_method"] == "True"
                  else "no_vulnerable_path_through_a_label"].append(r["cve"])
    b, n = split["with_barrier"], split["without_barrier"]
    for c in (b, n):
        c["wilson"] = S.wilson(c["correct"], c["accepted"])
    out = {"split": split, "fisher": S.fisher(b["correct"], b["accepted"] - b["correct"], n["correct"],
                                              n["accepted"] - n["correct"]), "false_accepts": kinds, "paths": {}}
    for cve, c in json.load(open(os.path.join(DATA, "sarif_review.json"))).items():
        out["paths"][cve] = {side: {"paths": len(c["paths"][side]), "through_changed_callable":
                                    sum(through(p, c["changed_callables"][side]) for p in c["paths"][side])
                                    if c["changed_callables"] else None} for side in ("old", "new")}
    out = S.rnd(out)
    json.dump(out, open(os.path.join(DATA, "barrier_split.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
