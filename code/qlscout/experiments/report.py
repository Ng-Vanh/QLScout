from __future__ import annotations

import argparse
import glob
import json
import os
import re
import statistics as stats
from collections import Counter

from .. import config
from ..cli import load_cases
from . import published as P

FINAL = {"accepted", "refused", "flagged", "invalid"}


def _true(v) -> bool:
    return str(v) in ("True", "true", "1")


def outcomes(run: str) -> dict:
    """cve -> record of one run (final outcomes only)."""
    out = {}
    for f in glob.glob(os.path.join(config.WORK, "*", "runs", run, "result.json")):
        d = os.path.dirname(f)
        cve = d.split(os.sep)[-3]
        try:
            r = json.load(open(f))
        except Exception:  # noqa: BLE001
            continue
        st = r.get("status")
        if st not in FINAL:
            continue
        g = os.path.join(d, "gt.json")
        gt = json.load(open(g)) if os.path.isfile(g) else {}
        out[cve] = {"status": st, "success": st == "accepted" and _true(gt.get("Success")), "r": r, "dir": d}
    return out


def qlcoder() -> dict:
    rows = P.read(P.RESULTS["QLCoder"])
    key = [k for k in rows[0] if "cve" in k.lower()][0]
    return {r[key]: bool(r["Success"]) for r in rows}


def summary(o: dict, cves) -> dict:
    sel = [o[c] for c in cves if c in o]
    acc = [x for x in sel if x["status"] == "accepted"]
    succ = sum(x["success"] for x in sel)
    return {"n": len(sel), "accepted": len(acc), "success": succ, "false_accepts": len(acc) - sum(x["success"] for x in acc),
            "precision": round(succ / len(acc), 3) if acc else None,
            "success_rate": round(succ / len(sel), 3) if sel else None,
            "refused": sum(x["status"] == "refused" for x in sel), "flagged": sum(x["status"] == "flagged" for x in sel),
            "invalid": sum(x["status"] == "invalid" for x in sel)}


def infra_refusal(x: dict) -> bool:
    """Refused before any search step because fact extraction or a query hit the time limit of the machine."""
    r = x["r"]
    return (x["status"] == "refused" and str(r.get("summary", "")).startswith("cost")
            and int(r.get("codeql_runs") or 0) == 0)


def reason(x: dict) -> str:
    s = str(x["r"].get("summary", ""))
    if x["status"] == "flagged":
        return "flagged (no analyzable source change)"
    if s.startswith("cost") or "timeout" in s or "timed out" in s:
        return "cost (analyzer time limit)"
    if s.startswith("unexplained"):
        return "unexplained (no causal barrier)"
    if s.startswith("spec-gap"):
        return "spec-gap (no source-sink pair reaches the patch)"
    if s.startswith("budget"):
        return "budget"
    return "other"


# a query is location-anchored when it compares a file path or a line number with a literal of this repository
LOC = re.compile(r'(getRelativePath|getAbsolutePath|getBaseName|getStem)\(\)\s*(=|\.matches\(|\.regexpMatch\()\s*"[^"%]*\.(java|py)"'
                 r'|getStartLine\(\)\s*(=|<|>|<=|>=)\s*\d+|getEndLine\(\)\s*(=|<|>|<=|>=)\s*\d+')


def repo_packages(cve: str) -> set:
    """Java packages of the changed files (`.../java/org/apache/x/...` -> `org.apache.x`)."""
    f = os.path.join(config.case_dir(cve), "delta.json")
    out = set()
    if not os.path.isfile(f):
        return out
    for d in json.load(open(f)):
        for path in (d.get("old_path"), d.get("new_path")):
            if path and "/java/" in path:
                segs = path.split("/java/", 1)[1].split("/")[:-1]
                if len(segs) >= 2:
                    out.add(".".join(segs[:3]))
    return out


def internal_names(x: dict, cve: str) -> bool:
    """The query names a class or package of the repository itself (string literal in its own package)."""
    t = query_text(x)
    return any(re.search(r'"' + re.escape(p) + r'[."]', t) for p in repo_packages(cve))


def query_text(x: dict) -> str:
    qs = sorted(glob.glob(os.path.join(x["dir"], "query", "*.ql")) + glob.glob(os.path.join(x["dir"], "query", "*.qll")))
    return "\n".join(open(q, errors="ignore").read() for q in qs)


def anchoring(o: dict, cves) -> dict:
    acc = [(c, o[c]) for c in cves if c in o and o[c]["status"] == "accepted"]
    succ = [(c, x) for c, x in acc if x["success"]]
    return {"accepted": len(acc), "location_anchored": sum(bool(LOC.search(query_text(x))) for _, x in acc),
            "internal_names": sum(internal_names(x, c) for c, x in acc),
            "success": len(succ), "success_location_anchored": sum(bool(LOC.search(query_text(x))) for _, x in succ),
            "success_internal_names": sum(internal_names(x, c) for c, x in succ)}


def rgx_h6(o: dict, cves) -> dict:
    acc = [o[c] for c in cves if c in o and o[c]["status"] == "accepted"]
    h6 = sum(_true((x["r"].get("solution") or {}).get("verified", {}).get("H6")) for x in acc if isinstance(x["r"].get("solution"), dict))
    tiers = Counter(str((x["r"].get("solution") or {}).get("T", "?")) for x in acc if isinstance(x["r"].get("solution"), dict))
    barrier = sum(bool((x["r"].get("solution") or {}).get("b")) for x in acc if isinstance(x["r"].get("solution"), dict))
    return {"accepted": len(acc), "no_internal_atom": h6, "tiers": dict(tiers), "with_barrier": barrier}


def _tokens(x: dict) -> int:
    u = x["r"].get("usage")
    if isinstance(u, dict):
        return int(u.get("prompt_tokens", 0)) + int(u.get("completion_tokens", 0))
    n = 0
    f = os.path.join(x["dir"], "agents.jsonl")
    if os.path.isfile(f):
        for line in open(f):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            u = e.get("usage") or {}
            n += int(u.get("prompt_tokens", 0) or 0) + int(u.get("completion_tokens", 0) or 0)
    return n


def cost(o: dict, cves) -> dict:
    sel = [o[c] for c in cves if c in o]
    acc = [x for x in sel if x["status"] == "accepted"]

    def med(v):
        return round(stats.median(v), 1) if v else None

    return {"n": len(sel), "accepted": len(acc),
            "runs_median_all": med([int(x["r"].get("codeql_runs") or 0) for x in sel]),
            "runs_median_acc": med([int(x["r"].get("codeql_runs") or 0) for x in acc]),
            "min_median_acc": med([float(x["r"].get("seconds") or 0) / 60 for x in acc]),
            "tokens_median_acc": med([_tokens(x) for x in acc])}


def alert_burden(o: dict, cves) -> dict:
    """X2d: alerts on the vulnerable version (M6), alert-level precision (QLCoder's definition) and alerts left on
    the fixed version, over the accepted queries of one method on the given CVEs."""
    rows = []
    for c in cves:
        x = o.get(c)
        if not x or x["status"] != "accepted":
            continue
        g = os.path.join(x["dir"], "gt.json")
        if not os.path.isfile(g):
            continue
        gt = json.load(open(g))
        rows.append((float(gt.get("vuln_num_results") or 0), float(gt.get("Precision") or 0),
                     float(gt.get("fixed_num_results") or 0)))
    return _burden(rows)


def _burden(rows) -> dict:
    if not rows:
        return {"n": 0}
    a, p, f = zip(*rows)
    return {"n": len(rows), "alerts_median": round(stats.median(a), 1), "alerts_mean": round(stats.mean(a), 1),
            "precision_mean": round(stats.mean(p), 3), "precision_median": round(stats.median(p), 3),
            "fixed_alerts_mean": round(stats.mean(f), 2), "fixed_silent": sum(x == 0 for x in f)}


def published_burden(name: str, cves) -> dict:
    rows = P.read(P.RESULTS[name])
    key = [k for k in rows[0] if "cve" in k.lower()][0]
    by = {r[key]: r for r in rows}
    out = []
    for c in cves:
        r = by.get(c)
        if r is None or r.get("vuln_num_results") in (None, ""):
            continue
        fx = r.get("fixed_num_results")
        out.append((float(r["vuln_num_results"]), float(r.get("Precision") or 0), float(fx) if fx not in (None, "") else float("nan")))
    res = _burden([(a, p, 0 if f != f else f) for a, p, f in out])
    if out and all(f != f for _, _, f in out):
        res.pop("fixed_alerts_mean", None)
        res.pop("fixed_silent", None)
    return res


def provisional_python_gt() -> dict:
    """Provisional D-test-P ground truth: every non-test function changed by the fix (all candidate rows of
    gt_python.csv, before the manual review). Reported as provisional; the reviewed GT replaces it."""
    import csv

    from ..lang import get as get_adapter

    ad = get_adapter("python")
    gt: dict = {}
    f = os.path.join(config.PKG, "experiments", "data", "gt_python.csv")
    for r in csv.DictReader(open(f)):
        path = r["file"]
        if ad.is_test_path(path) or os.path.basename(path) in ("tests.py", "test.py"):
            continue
        g = gt.setdefault(r["cve_id"], {"files": set(), "methods": set()})
        g["files"].add(path)
        g["methods"].add(f"{path}:{r['class']}:{r['method']}")
    return gt


def python_scores(o: dict, cves, gt: dict) -> dict:
    """T1 of every accepted Python run with the provisional GT (from the kept SARIF of both versions)."""
    from ..eval import score_case, score_sarif
    from .sarif import structure_cached

    for c in cves:
        x = o.get(c)
        if not x:
            continue
        x["success"] = False
        if x["status"] != "accepted" or c not in gt:
            continue
        old, new = (os.path.join(x["dir"], "gt", f"{s}.sarif") for s in ("old", "new"))
        if not (os.path.isfile(old) and os.path.isfile(new)):
            x["no_sarif"] = True
            continue
        v = score_sarif(c, json.load(open(old)), structure_cached(c, "old"), gt[c])
        f = score_sarif(c, json.load(open(new)), structure_cached(c, "new"), gt[c])
        x["success"] = bool(score_case(c, v, f)["Success"])
    # accepted runs whose SARIF was not downloaded cannot be scored: left out rather than counted as failures
    return {c: x for c, x in o.items() if not x.get("no_sarif")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(config.ROOT, "work", "report", "results.json"))
    args = ap.parse_args(argv)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)

    Q = qlcoder()
    sets = {n: [c.cve for c in load_cases([f])] for n, f in
            (("test_java", "test_java.json"), ("j60", "test_j60.json"), ("dev_java", "dev_java.json"),
             ("test_python", "test_python.json"), ("dev_python", "dev_python.json"), ("test_qlc", "test_qlc.json"))}
    idx = {c for v in sets.values() for c in v if os.path.isfile(os.path.join(config.case_dir(c), "prepared.json"))}
    runs = ["main_nollm", "main_llm", "b6", "b11", "b1", "b5", "b9", "b4", "b10", "b7_s1", "b7_s2", "b7_s3",
            "abl_a1", "abl_a2", "abl_a3", "abl_a6c", "abl_a7l1", "abl_a7l2", "abl_a13", "l7_small_r1", "l7_small_r2",
            "l7_small_r3", "l7_strong_r1", "l7_strong_r2", "l7_strong_r3", "x3_b10_nollm", "x3_b20_nollm", "x3_b80_nollm"]
    O = {r: outcomes(r) for r in runs}
    java = [c for c in sets["test_java"] if c in Q]
    res = {"datasets": {k: {"cases": len(v), "with_db": sum(c in idx for c in v)} for k, v in sets.items()},
           "qlcoder_published": {"n": len(Q), "success": sum(Q.values())}}

    # RQ1: every method on the CVEs where it has a final outcome, against QLCoder on the same CVEs
    t = {}
    for r in runs:
        cv = [c for c in java if c in O[r]]
        s = summary(O[r], cv)
        s["qlcoder_success"] = sum(Q[c] for c in cv)
        t[r] = s
    res["rq1_matched"] = t

    # RQ1: head-to-head with QLCoder (RGX configurations) and complementarity
    h2h = {}
    for r in ("main_nollm", "main_llm", "b6"):
        cv = [c for c in java if c in O[r]]
        ok = {c for c in cv if O[r][c]["success"]}
        q = {c for c in cv if Q[c]}
        h2h[r] = {"n": len(cv), "rgx": len(ok), "qlcoder": len(q), "both": len(ok & q), "only_rgx": len(ok - q),
                  "only_qlcoder": len(q - ok), "union": len(ok | q), "only_rgx_cves": sorted(ok - q)}
    both_cfg = [c for c in java if c in O["main_nollm"] and c in O["main_llm"]]
    anyok = {c for c in both_cfg if O["main_nollm"][c]["success"] or O["main_llm"][c]["success"]}
    qq = {c for c in both_cfg if Q[c]}
    h2h["rgx_either"] = {"n": len(both_cfg), "rgx": len(anyok), "qlcoder": len(qq), "both": len(anyok & qq),
                         "only_rgx": len(anyok - qq), "only_qlcoder": len(qq - anyok), "union": len(anyok | qq)}
    res["rq1_h2h"] = h2h

    # RQ1: within the compute budget (CVEs whose facts could be extracted on the evaluation machine)
    wb = {}
    for r in ("main_nollm", "main_llm"):
        cv = [c for c in java if c in O[r] and not infra_refusal(O[r][c])]
        s = summary(O[r], cv)
        s["qlcoder_success"] = sum(Q[c] for c in cv)
        s["excluded_infra"] = sum(1 for c in java if c in O[r] and infra_refusal(O[r][c]))
        wb[r] = s
    res["rq1_within_budget"] = wb

    # common set of RGX and the LLM-agent baselines
    common = [c for c in java if all(c in O[r] for r in ("main_nollm", "main_llm", "b4", "b10"))]
    res["rq1_common_agents"] = {"n": len(common), **{r: summary(O[r], common) for r in ("main_nollm", "main_llm", "b4", "b10", "b5", "b1", "b9")},
                                "qlcoder_success": sum(Q[c] for c in common)}

    # refusal reasons
    rr = {}
    for r in ("main_nollm", "main_llm"):
        c = Counter(reason(O[r][x]) for x in java if x in O[r] and O[r][x]["status"] in ("refused", "flagged"))
        cq = Counter(reason(O[r][x]) for x in java if x in O[r] and O[r][x]["status"] in ("refused", "flagged") and Q[x])
        rr[r] = {k: {"n": v, "qlcoder_solved": cq.get(k, 0)} for k, v in c.most_common()}
    res["refusals"] = rr

    # RQ2: quality
    q2 = {}
    for r in ("main_nollm", "main_llm", "b6", "b11", "b4", "b10", "b9", "b5"):
        cv = [c for c in java if c in O[r]]
        q2[r] = anchoring(O[r], cv)
    for r in ("main_nollm", "main_llm", "b6", "b11"):
        q2[r].update(rgx_h6(O[r], [c for c in java if c in O[r]]))
    res["rq2_quality"] = q2

    # RQ2 / X2d: alert burden against the published results
    x2d = {}
    for r in ("main_nollm", "main_llm"):
        both = [c for c in java if c in O[r] and O[r][c]["success"] and Q.get(c)]
        x2d[f"{r}_vs_qlcoder_both_success"] = {"cves": len(both), r: alert_burden(O[r], both),
                                               "QLCoder": published_burden("QLCoder", both)}
        acc = [c for c in java if c in O[r] and O[r][c]["status"] == "accepted"]
        for pub in ("QLCoder", "IRIS", "CodeQL"):
            rows = P.read(P.RESULTS[pub]); key = [k for k in rows[0] if "cve" in k.lower()][0]
            have = {x[key] for x in rows}
            cv = [c for c in acc if c in have]
            x2d[f"{r}_vs_{pub}_accepted"] = {"cves": len(cv), r: alert_burden(O[r], cv), pub: published_burden(pub, cv)}
    for r in ("b4", "b10", "b5", "b9", "b1", "b6"):
        x2d[f"{r}_accepted"] = alert_burden(O[r], [c for c in java if c in O[r]])
    res["rq2_alerts"] = x2d

    # RQ3: cost
    res["rq3_cost"] = {r: cost(O[r], [c for c in java if c in O[r]]) for r in ("main_nollm", "main_llm", "b6", "b11", "b4", "b10", "b9", "b5", "b1")}
    xb = {}
    for r in ("x3_b10_nollm", "x3_b20_nollm", "x3_b80_nollm"):
        cv = [c for c in java if c in O[r] and c in O["main_nollm"]]
        xb[r] = {"n": len(cv), "success": sum(O[r][c]["success"] for c in cv), "main_success": sum(O["main_nollm"][c]["success"] for c in cv),
                 "accepted": sum(O[r][c]["status"] == "accepted" for c in cv)}
    res["rq3_budget"] = xb

    # RQ4: ablations against the full no-LLM configuration on the same CVEs
    ab = {}
    for r in ("abl_a1", "abl_a2", "abl_a3", "abl_a6c", "abl_a7l1", "abl_a7l2", "abl_a13", "b6", "b11", "b7_s1", "b7_s2", "b7_s3"):
        base = "main_llm" if r in ("b6", "b11") else "main_nollm"
        cv = [c for c in java if c in O[r] and c in O[base]]
        ab[r] = {"base": base, "n": len(cv), "success": sum(O[r][c]["success"] for c in cv),
                 "accepted": sum(O[r][c]["status"] == "accepted" for c in cv),
                 "base_success": sum(O[base][c]["success"] for c in cv),
                 "base_accepted": sum(O[base][c]["status"] == "accepted" for c in cv),
                 "runs_median": cost(O[r], cv)["runs_median_all"], "base_runs_median": cost(O[base], cv)["runs_median_all"]}
    res["rq4_ablation"] = ab

    # RQ6: Python (D-test-P) with the provisional ground truth
    pgt = provisional_python_gt()
    py = sets["test_python"]
    PO = {r: python_scores(outcomes(r), py, pgt) for r in ("main_nollm", "main_llm", "b6", "b5", "b9", "b4", "b10")}
    pr = {r: summary(PO[r], [c for c in py if c in PO[r]]) for r in PO}
    common_py = [c for c in py if all(c in PO[r] for r in PO)]
    res["rq6_python"] = {"gt_cves": len([c for c in py if c in pgt]), "per_method": pr, "common_n": len(common_py),
                         "common": {r: summary(PO[r], common_py) for r in PO},
                         "cost": {r: cost(PO[r], [c for c in py if c in PO[r]]) for r in ("main_nollm", "main_llm", "b4", "b10")}}

    # RQ5: role of the LLM
    cv = [c for c in java if c in O["main_nollm"] and c in O["main_llm"]]
    res["rq5_llm"] = {"n": len(cv), "nollm": summary(O["main_nollm"], cv), "llm": summary(O["main_llm"], cv),
                      "nollm_cost": cost(O["main_nollm"], cv), "llm_cost": cost(O["main_llm"], cv),
                      "agree_success": sum(O["main_nollm"][c]["success"] == O["main_llm"][c]["success"] for c in cv),
                      "only_llm": sum(O["main_llm"][c]["success"] and not O["main_nollm"][c]["success"] for c in cv),
                      "only_nollm": sum(O["main_nollm"][c]["success"] and not O["main_llm"][c]["success"] for c in cv)}
    models = {}
    for m in ("l7_small", "l7_strong"):
        reps = [f"{m}_r{i}" for i in (1, 2, 3)]
        cv = [c for c in java if all(c in O[r] for r in reps)]
        models[m] = {"n": len(cv), "per_rep": [summary(O[r], cv) for r in reps],
                     "stable": sum(len({O[r][c]["success"] for r in reps}) == 1 for c in cv)}
    res["rq5_models"] = models

    json.dump(res, open(args.out, "w"), indent=1, sort_keys=True)
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
