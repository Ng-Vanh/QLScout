from __future__ import annotations

import argparse
import csv
import json
import os
from collections import defaultdict

from . import config
from .cli import load_cases

QLCODER = os.environ.get("QLCODER_DIR", os.path.join(config.ROOT, "work", "baselines", "qlcoder"))


def ground_truth() -> dict:
    gt = defaultdict(set)
    path = os.path.join(QLCODER, "data", "fix_info.csv")
    for r in csv.DictReader(open(path)):
        if "/test" in r["file"].lower():
            continue
        gt[r["cve_id"]].add((r["file"], r["class"], r["method"]))
    return gt


# ------------------------------------------------------------------ T1: QLCoder-compatible scoring
def _is_test_file(path: str) -> bool:
    """QLCoder's test-file filter (src/evaluation.py, _is_test_file), verbatim."""
    low = path.lower()
    base = os.path.basename(low)
    if "/test/" in low or "/tests/" in low:
        return True
    if (base.endswith("test.java") or base.endswith("tests.java") or base.startswith("test")
            or base.endswith("testcase.java") or "unittest" in base or "integrationtest" in base):
        return True
    return any(p in base for p in ("testutil", "testhelper", "testbase", "abstracttest", "mocktest", "dummytest"))


PY_GT = os.path.join(config.PKG, "experiments", "data", "gt_python.csv")


def fixed_locations(cve: str, lang: str = "java") -> dict:
    """GT files and `file:class:method` keys of one CVE, as QLCoder's _extract_fixed_locations builds them.
    Python (D-test-P): rows of experiments/data/gt_python.csv that a person marked reviewed = 'y'."""
    files, methods = set(), set()
    if lang == "python":
        if os.path.isfile(PY_GT):
            for r in csv.DictReader(open(PY_GT)):
                if r["cve_id"] == cve and r.get("reviewed", "").strip().lower() == "y":
                    files.add(r["file"])
                    if r["method"]:  # a module-level fix has a file-level row only (Python functions may have no class)
                        methods.add(f"{r['file']}:{r['class']}:{r['method']}")
        return {"files": files, "methods": methods}
    for r in csv.DictReader(open(os.path.join(QLCODER, "data", "fix_info.csv"))):
        if r["cve_id"] != cve or not r["file"].endswith(".java") or _is_test_file(r["file"]):
            continue
        files.add(r["file"])
        if r["method"] and r["class"]:
            methods.add(f"{r['file']}:{r['class']}:{r['method']}")
    return {"files": files, "methods": methods}


def _variants(uri: str) -> set:
    """QLCoder's _generate_sarif_path_variants, verbatim."""
    norm = uri.replace("file://", "")
    parts = norm.split("/")
    out = set()
    if "src" in parts:
        i = parts.index("src")
        out.add("/".join(parts[i:]))
        for s in range(max(0, i - 2), i):
            if s < len(parts) and parts[s] and len(parts[s]) < 50 and not parts[s].startswith("/"):
                out.add("/".join(parts[s:]))
    if not norm.startswith("/") and len(norm) < 200:
        out.add(norm)
    return out


class _Index:
    """Enclosing class / method of a (file, line), closest start line first (QLCoder's rule)."""

    def __init__(self, structure: dict):
        self.by = {}
        for k in ("classes", "methods"):
            d = defaultdict(list)
            for name, file, a, b in structure[k]:
                d[file].append((a, b, name))
            for v in d.values():
                v.sort(key=lambda x: -x[0])
            self.by[k] = d

    def enclosing(self, k: str, file: str, line: int):
        for a, b, name in self.by[k].get(file, ()):
            if a <= line <= b:
                return name
        return None

    def method_keys(self, uri: str, line: int) -> set:
        f = uri.replace("file://", "")
        c, m = self.enclosing("classes", f, line), self.enclosing("methods", f, line)
        if m is not None and c is None and f.endswith(".py"):
            c = ""  # Python module-level functions have no class (Java keeps QLCoder's rule)
        if c is None or m is None:
            return set()
        return {f"{v}:{c}:{m}" for v in _variants(f)}


def score_sarif(cve: str, sarif: dict, structure: dict, gt: dict | None = None) -> dict:
    """QLCoder's evaluate_sarif_result_with_locations on one version: num_results, num_paths, recall_file/method,
    tp_paths_file/method, tp_results_file/method; plus `gt_methods_hit` (for M4 recall over GT methods)."""
    from .experiments.sarif import flows, locations, results

    gt = gt or fixed_locations(cve)
    idx = _Index(structure)
    rs = results(sarif)
    gt_m, gt_f = gt["methods"], gt["files"]
    tp_paths_f = tp_paths_m = total = 0
    tp_res_f, tp_res_m, hit_methods = set(), set(), set()
    any_flow = any(r.get("codeFlows") for r in rs)
    for i, r in enumerate(rs):
        units = flows(r) if any_flow else [[x] for x in locations(r)]
        for unit in units:
            files = set().union(*[_variants(u) for u, _ in unit]) if unit else set()
            methods = set().union(*[idx.method_keys(u, ln) for u, ln in unit]) if unit else set()
            if files & gt_f:
                tp_res_f.add(i)
                tp_paths_f += 1 if any_flow else 0
            if methods & gt_m:
                tp_res_m.add(i)
                tp_paths_m += 1 if any_flow else 0
                hit_methods |= methods & gt_m
            total += 1
    return {"num_results": len(rs), "num_paths": total, "recall_file": bool(tp_res_f), "recall_method": bool(tp_res_m),
            "tp_paths_file": tp_paths_f, "tp_results_file": len(tp_res_f), "tp_paths_method": tp_paths_m,
            "tp_results_method": len(tp_res_m), "gt_methods": len(gt_m), "gt_methods_hit": len(hit_methods)}


def score_case(cve: str, vuln: dict, fixed: dict | None) -> dict:
    """Case-level metrics. Success = vuln_recall_method and not fixed_recall_method (checked against every row of
    QLCoder.csv). Precision = vuln_tp_results_method / vuln_num_results; Recall = vuln_recall_method (0/1), as in the
    published CSVs. `gt_recall` = GT methods with an alert / |GT methods| (our M4 recall)."""
    out = {f"vuln_{k}": v for k, v in vuln.items()}
    if fixed is not None:
        out.update({f"fixed_{k}": v for k, v in fixed.items()})
    rec = 1.0 if vuln["recall_method"] else 0.0
    prec = vuln["tp_results_method"] / vuln["num_results"] if vuln["num_results"] else 0.0
    out.update({
        "Success": bool(vuln["recall_method"] and fixed is not None and not fixed["recall_method"]),
        "Precision": prec, "FDR": 1 - prec if vuln["num_results"] else None, "Recall": rec,
        "F1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0,
        "gt_recall": vuln["gt_methods_hit"] / vuln["gt_methods"] if vuln["gt_methods"] else None,
    })
    g = out["gt_recall"] or 0.0
    out["F1_gt"] = 2 * prec * g / (prec + g) if prec + g else 0.0
    return out


def score_files(cve: str, sarif_old: str, sarif_new: str | None, lang: str = "java") -> dict | None:
    """Score two SARIF files of one case with the cached code structure of its databases; None without GT."""
    from .experiments.sarif import structure_cached

    gt = fixed_locations(cve, lang)  # Python: reviewed D-test-P rows only; none yet -> None
    if not gt["methods"] and not gt["files"]:
        return None
    v = score_sarif(cve, json.load(open(sarif_old)), structure_cached(cve, "old"), gt)
    f = score_sarif(cve, json.load(open(sarif_new)), structure_cached(cve, "new"), gt) if sarif_new else None
    return score_case(cve, v, f)


# ------------------------------------------------------------------ E2 (changed region vs GT)
def changed_region(cve: str) -> set:
    out = set()
    for side in ("old", "new"):
        p = os.path.join(config.case_dir(cve), "facts", side, "delta.json")
        if os.path.isfile(p):
            for name, file, *_ in json.load(open(p)):
                out.add((file, name.rsplit(".", 1)[-1]))
    return out


def e2(cve: str, gt: dict | None = None) -> dict:
    gt = gt if gt is not None else ground_truth()
    g = {(f, m) for f, _, m in gt.get(cve, set())}
    region = changed_region(cve)
    hit = len(region & g)
    return {"E2_region_recall": round(hit / len(g), 3) if g else None,
            "E2_region_precision": round(hit / len(region), 3) if region else None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="+", default=["dev_java.json"])
    ap.add_argument("--run", default="", help="run name (see qlscout --run)")
    ap.add_argument("--gt", action="store_true", help="T1: run the final query on both databases and score it")
    ap.add_argument("--threads", type=int, default=0)
    args = ap.parse_args(argv)
    config.RUN = args.run
    gt = ground_truth()
    rows = []
    for c in load_cases(args.cases):
        rp = os.path.join(config.run_dir(c.cve), "result.json")
        res = json.load(open(rp)) if os.path.isfile(rp) else {"status": "missing"}
        row = {"cve": c.cve, "status": res.get("status"), "runs": res.get("codeql_runs"), "sec": res.get("seconds"),
               **e2(c.cve, gt), "summary": res.get("summary", "")[:120]}
        if args.gt:
            from .experiments.gt import score_run_case

            row.update(score_run_case(c, threads=args.threads) or {})
        rows.append(row)
    for r in rows:
        print(json.dumps(r, default=str))
    acc = sum(r["status"] == "accepted" for r in rows)
    print(f"accepted {acc}/{len(rows)}")
    if args.gt:
        ok = sum(bool(r.get("Success")) for r in rows)
        print(f"Success (QLCoder criterion) {ok}/{len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
