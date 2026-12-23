"""Split the accepted Java queries by how the ground-truth labels of their CVE overlap the changed region.

Uses only released files: `Evidence/data/gt_overlap_java_rows.csv` (one row per label) and `kaggle_units.json` (outcome
per run and CVE, last final outcome). Labels in test files are left out, as in the scorer (`qlscout.eval`): the changed
region excludes tests by definition. Strata: `all` / `some` / `none`: all, some or none of the labels that have a line
span lie in the region; `no_span`: labels without a line span; `no_label`: the CVE has no label outside tests.

    QLCODER_DIR=/path/to/qlcoder python Evidence/scripts/label_strata.py   ->  Evidence/data/label_strata.json
"""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "code"))

from qlscout.cli import load_cases  # noqa: E402
from qlscout.eval import _is_test_file  # noqa: E402
from qlscout.experiments import report, stats_report as S  # noqa: E402

DATA = os.path.join(ROOT, "Evidence", "data")
STRATA = ("all", "some", "none", "no_span", "no_label")


def stratum(rows: list[dict]) -> str:
    span = [r for r in rows if r["has_span"] == "True"]
    if not rows:
        return "no_label"
    if not span:
        return "no_span"
    inside = sum(r["method_in_region"] == "True" for r in span)
    return "all" if inside == len(span) else "some" if inside else "none"


def main() -> None:
    labels = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(DATA, "gt_overlap_java_rows.csv"))):
        if not _is_test_file(r["file"]):
            labels[r["cve"]].append(r)
    published = report.qlcoder()
    java = [c.cve for c in load_cases(["test_java.json"]) if c.cve in published]
    of = {c: stratum(labels[c]) for c in java}
    units = S.units()
    search, agent = units["main_llm"], units["b12"]
    combo = {c: (agent[c] if x["status"] == "refused" else x) for c, x in search.items() if x["status"] != "refused" or c in agent}
    out = {}
    for name, res in (("QLScout", search), ("QLScout-NoLLM", units["main_nollm"]), ("QLScout+Agent", combo), ("PatchSig", units["b5"])):
        t = {s: {"cves": 0, "correct": 0, "wrong": 0} for s in STRATA}
        for c in java:
            if c in res:
                cell = t[of[c]]
                cell["cves"] += 1
                cell["correct"] += S.ok(res[c])
                cell["wrong"] += S.fa(res[c])
        out[name] = t
    path = os.path.join(DATA, "label_strata.json")
    json.dump(out, open(path, "w"), indent=1)
    for name, t in out.items():
        print(f"{name:14}", "  ".join(f"{s} {v['correct']}/{v['correct'] + v['wrong']} of {v['cves']}" for s, v in t.items()))
    print(path)


if __name__ == "__main__":
    main()
