"""Statistical tests for the tables of Chapter 4, computed from the stored logs only (no new run).

Java per-CVE outcomes are rebuilt from `results/kaggle_units.json` (last final outcome of each (run, CVE); this
reproduces every Java count of `report_results.json` / `report_extras.json`), QLCoder from its published per-CVE
results. Python per-CVE Success is not stored in the units (it is rescored locally), so the Python comparisons use
the counts of `report_results.json` with unpaired tests (Fisher), which is stated next to each of them.

Reported: Wilson 95% intervals, exact McNemar on paired CVEs with Holm correction per family, Fisher's exact test
and odds ratios for the H6 label, the check of Corollary 3.19, the year split (training-data contamination) and the
model comparison on the common CVEs. `selective` compares methods that may refuse (accepted / correct / not answered,
precision on the CVEs both methods accept); `cluster_ci` gives 95% percentile bootstrap intervals of the main
differences, resampling repositories, because several CVEs come from the same repository.

    python -m qlscout.experiments.stats_report [--out qlscout/experiments/results/stats.json]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
from collections import Counter, defaultdict

from ..cli import load_cases
from . import report as R
from .stats import holm, mcnemar

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FINAL = {"accepted", "refused", "flagged", "invalid"}


# ------------------------------------------------------------------ elementary statistics
def wilson(k: int, n: int, z: float = 1.959964) -> dict:
    if n == 0:
        return {"k": k, "n": n, "p": None, "lo": None, "hi": None}
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return {"k": k, "n": n, "p": round(p, 4), "lo": round(max(0.0, c - h), 4), "hi": round(min(1.0, c + h), 4)}


def fisher(a: int, b: int, c: int, d: int) -> dict:
    """Two-sided Fisher exact test on [[a, b], [c, d]] (sum of tables no more likely than the observed one)."""
    r1, r2, c1, n = a + b, c + d, a + c, a + b + c + d

    def pr(x):
        return math.comb(r1, x) * math.comb(r2, c1 - x) / math.comb(n, c1)

    p0 = pr(a)
    lo, hi = max(0, c1 - r2), min(r1, c1)
    p = sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-9))
    # Haldane-Anscombe correction keeps the odds ratio finite with a zero cell
    orr = ((a + .5) * (d + .5)) / ((b + .5) * (c + .5))
    return {"table": [[a, b], [c, d]], "p": min(1.0, p), "odds_ratio": round(orr, 2)}


# ------------------------------------------------------------------ per-CVE outcomes from the logs
def units() -> dict:
    out: dict = {}
    for x in json.load(open(os.path.join(RES, "kaggle_units.json"))):
        if "run" in x and x["status"] in FINAL:
            out.setdefault(x["run"], {})[x["cve"]] = x  # file order: the last final outcome wins
    return out


def ok(x) -> bool:
    return x is not None and x["status"] == "accepted" and str(x.get("Success")) in ("True", "true", "1")


def fa(x) -> bool:
    return x is not None and x["status"] == "accepted" and not ok(x)


def paired(name_a, A, name_b, B, cves, pred=ok) -> dict:
    a = [pred(A.get(c)) if isinstance(A, dict) else A(c) for c in cves]
    b = [pred(B.get(c)) if isinstance(B, dict) else B(c) for c in cves]
    m = mcnemar(a, b)
    return {"a": name_a, "b": name_b, "n": len(cves), "a_count": sum(a), "b_count": sum(b),
            "only_a": m["a_only"], "only_b": m["b_only"], "p": m["p"]}


def with_holm(family: dict) -> dict:
    adj = holm({k: v["p"] for k, v in family.items()})
    for k, v in family.items():
        v["p_holm"] = adj[k]
    return family


def cluster_bootstrap(cves, repo_of: dict, stat, n: int = 20000, seed: int = 2026) -> dict:
    """95% percentile interval of `stat(cves)` when whole repositories are resampled with replacement. A resample on
    which the statistic is undefined (no accepted query) is dropped; `resamples` counts those kept."""
    groups = defaultdict(list)
    for c in cves:
        groups[repo_of[c]].append(c)
    keys = sorted(groups)
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        v = stat([c for _ in keys for c in groups[keys[rng.randrange(len(keys))]]])
        if v is not None:
            vals.append(v)
    vals.sort()
    m = len(vals)
    return {"estimate": stat(cves), "lo": vals[int(0.025 * m)], "hi": vals[int(0.975 * m) - 1], "cves": len(cves),
            "repositories": len(keys), "resamples": m, "seed": seed}


def rnd(o):
    if isinstance(o, float):
        return float(f"{o:.3g}") if o < 0.001 else round(o, 4)
    if isinstance(o, dict):
        return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, list):
        return [rnd(v) for v in o]
    return o


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(RES, "stats.json"))
    args = ap.parse_args(argv)

    O = units()
    Q = R.qlcoder()
    QL = {c: ({"status": "accepted", "Success": v}) for c, v in Q.items()}
    java = [c.cve for c in load_cases(["test_java.json"]) if c.cve in Q]
    j60 = {c.cve for c in load_cases(["test_j60.json"])}
    L, N = O["main_llm"], O["main_nollm"]

    # QLScout+Agent: the search answer unless it refused, then the second stage (b12; b10 for the NoCert variant)
    def combine(fb):
        return {c: (fb[c] if x["status"] == "refused" else x) for c, x in L.items() if x["status"] != "refused" or c in fb}

    H, Hn = combine(O["b12"]), combine(O["b10"])
    res: dict = {"source": "kaggle_units.json (last final outcome per run and CVE) + QLCoder published per-CVE results"}

    # ---------------------------------------------------------- Wilson intervals of the headline rates
    def rates(o, cv):
        sel = [o[c] for c in cv if c in o]
        acc = [x for x in sel if x["status"] == "accepted"]
        s = sum(ok(x) for x in sel)
        return {"success": wilson(s, len(sel)), "precision": wilson(s, len(acc)), "false_accepts": len(acc) - s}

    hv = [c for c in java if c in H]
    common49 = [c for c in java if c in j60 and all(c in d for d in (H, Hn, O["b10"], O["b4"], L, N))]
    W = {"D-QLC": {"QLScout+Agent": rates(H, hv), "QLScout": rates(L, [c for c in java if c in L]),
                   "QLScout-NoLLM": rates(N, [c for c in java if c in N]), "PatchSig": rates(O["b5"], [c for c in java if c in O["b5"]]),
                   "QLScout-Min": rates(O["b6"], [c for c in java if c in O["b6"]]),
                   "QLCoder (published)": {"success": wilson(sum(Q[c] for c in hv), len(hv))}},
         "D-test-J60 (49)": {n: rates(d, common49) for n, d in (("QLScout+Agent", H), ("QLScout", L), ("QLScout-NoLLM", N),
                                                               ("LLM-Agent", O["b4"]), ("LLM-Agent+Check", O["b10"]))}}
    W["D-test-J60 (49)"]["QLCoder (published)"] = {"success": wilson(sum(Q[c] for c in common49), len(common49))}
    py = json.load(open(os.path.join(RES, "report_results.json")))["rq6_python"]["per_method"]
    names = {"main_llm": "QLScout", "main_nollm": "QLScout-NoLLM", "b6": "QLScout-Min", "b4": "LLM-Agent",
             "b10": "LLM-Agent+Check", "b5": "PatchSig", "b9": "LLM-OneShot"}
    W["D-test-P"] = {names[k]: {"success": wilson(v["success"], v["n"]), "precision": wilson(v["success"], v["accepted"]),
                                "false_accepts": v["false_accepts"]} for k, v in py.items()}
    res["wilson"] = W

    # ---------------------------------------------------------- paired comparisons (exact McNemar, Holm per family)
    lv = [c for c in java if c in L and c in N]
    f1 = {
        "QLScout+Agent vs QLCoder (D-QLC)": paired("QLScout+Agent", H, "QLCoder", QL, hv),
        "QLScout vs QLCoder (D-QLC)": paired("QLScout", L, "QLCoder", QL, [c for c in java if c in L]),
        "QLScout-NoLLM vs QLCoder (D-QLC)": paired("QLScout-NoLLM", N, "QLCoder", QL, [c for c in java if c in N]),
        "QLScout+Agent vs QLCoder (J60-49)": paired("QLScout+Agent", H, "QLCoder", QL, common49),
        "LLM-Agent vs QLCoder (J60-49)": paired("LLM-Agent", O["b4"], "QLCoder", QL, common49),
        "LLM-Agent+Check vs QLCoder (J60-49)": paired("LLM-Agent+Check", O["b10"], "QLCoder", QL, common49),
        "QLScout+Agent vs LLM-Agent+Check (J60-49)": paired("QLScout+Agent", H, "LLM-Agent+Check", O["b10"], common49),
        "QLScout+Agent vs LLM-Agent (J60-49)": paired("QLScout+Agent", H, "LLM-Agent", O["b4"], common49),
        "QLScout vs LLM-Agent (J60-49)": paired("QLScout", L, "LLM-Agent", O["b4"], common49),
    }
    res["rq_success_vs_qlcoder_and_agents"] = with_holm(f1)
    f2 = {
        "false accepts: LLM-Agent+Check vs LLM-Agent (J60-49)": paired("LLM-Agent+Check", O["b10"], "LLM-Agent", O["b4"], common49, fa),
        "false accepts: QLScout vs LLM-Agent (J60-49)": paired("QLScout", L, "LLM-Agent", O["b4"], common49, fa),
        "false accepts: QLScout+Agent vs LLM-Agent (J60-49)": paired("QLScout+Agent", H, "LLM-Agent", O["b4"], common49, fa),
        "false accepts: QLScout vs PatchSig (D-QLC)": paired("QLScout", L, "PatchSig", O["b5"], [c for c in java if c in L and c in O["b5"]], fa),
        "success: LLM-Agent+Check vs LLM-Agent (J60-49)": paired("LLM-Agent+Check", O["b10"], "LLM-Agent", O["b4"], common49),
    }
    res["rq_reliability"] = with_holm(f2)
    # ---------------------------------------------------------- comparison of methods that may refuse
    def answers(o, cv):
        sel = [o[c] for c in cv if c in o]
        st = Counter(x["status"] for x in sel)
        s = sum(ok(x) for x in sel)
        return {"n": len(sel), "accepted": st["accepted"], "correct": s, "false_accepts": st["accepted"] - s,
                "refused": st["refused"], "flagged": st["flagged"], "invalid": st["invalid"]}

    def accepted(x):
        return x is not None and x["status"] == "accepted"

    def both_accept(A, B, cv):
        cv = [c for c in cv if accepted(A.get(c)) and accepted(B.get(c))]
        m = paired("a", A, "b", B, cv)
        return {"n": len(cv), "a_correct": m["a_count"], "b_correct": m["b_count"], "only_a": m["only_a"], "only_b": m["only_b"], "p": m["p"]}

    j_l, j_a = answers(L, common49), answers(O["b4"], common49)
    res["selective"] = {
        "D-test-J60 (49)": {n: answers(d, common49) for n, d in (("QLScout", L), ("LLM-Agent", O["b4"]), ("LLM-Agent+Check", O["b10"]),
                                                                ("QLScout+Agent", H))},
        "D-QLC": {n: answers(d, java) for n, d in (("QLScout", L), ("QLScout-NoLLM", N), ("PatchSig", O["b5"]),
                                                  ("LLM-OneShot", O["b9"]))},
        "precision QLScout vs LLM-Agent (J60-49)": {"test": "Fisher exact on accepted queries (correct / wrong), unpaired",
                                                    **fisher(j_l["correct"], j_l["false_accepts"], j_a["correct"], j_a["false_accepts"])},
        "both accept: QLScout vs LLM-Agent (J60-49)": both_accept(L, O["b4"], common49),
        "both accept: QLScout vs PatchSig (D-QLC)": both_accept(L, O["b5"], java)}

    # ---------------------------------------------------------- intervals clustered by repository
    repo_of = {c.cve: c.slug for c in load_cases(["test_java.json"])}

    def precision(o, cv):
        acc = [c for c in cv if accepted(o.get(c))]
        return sum(ok(o[c]) for c in acc) / len(acc) if acc else None

    def d_precision(A, B):
        def f(cv):
            a, b = precision(A, cv), precision(B, cv)
            return None if a is None or b is None else a - b
        return f

    def d_success(A, B):
        return lambda cv: sum(ok(A[c]) - ok(B[c]) for c in cv) / len(cv)

    res["cluster_ci"] = {
        "precision: LLM-Agent+Check - LLM-Agent (J60-49)": cluster_bootstrap(common49, repo_of, d_precision(O["b10"], O["b4"])),
        "precision: QLScout - LLM-Agent (J60-49)": cluster_bootstrap(common49, repo_of, d_precision(L, O["b4"])),
        "precision: QLScout (D-QLC)": cluster_bootstrap([c for c in java if c in L], repo_of, lambda cv: precision(L, cv)),
        "success: QLScout+Agent - LLM-Agent+Check (J60-49)": cluster_bootstrap(common49, repo_of, d_success(H, O["b10"])),
        "success: QLScout+Agent - QLCoder published (D-QLC)": cluster_bootstrap(hv, repo_of, d_success(H, QL))}

    # Python: per-CVE Success not stored -> unpaired Fisher on counts
    b4, b10 = py["b4"], py["b10"]
    res["python_false_accepts_checker"] = {"test": "Fisher exact, unpaired (per-CVE Python scores not in the logs)",
                                          "LLM-Agent": [b4["false_accepts"], b4["n"]], "LLM-Agent+Check": [b10["false_accepts"], b10["n"]],
                                          **fisher(b10["false_accepts"], b10["n"] - b10["false_accepts"], b4["false_accepts"], b4["n"] - b4["false_accepts"])}
    res["python_precision_qlscout_vs_agent"] = {"test": "Fisher exact on accepted queries (correct / wrong), unpaired",
                                                **fisher(py["main_llm"]["success"], py["main_llm"]["false_accepts"], b4["success"], b4["false_accepts"])}

    # ---------------------------------------------------------- stages of the combination
    first = [c for c in hv if L[c]["status"] != "refused"]
    second = [c for c in hv if L[c]["status"] == "refused"]
    res["combination_stages"] = {"n": len(hv), "search_success": sum(ok(L[c]) for c in first), "search_fa": sum(fa(L[c]) for c in first),
                                 "agent_cases": len(second), "agent_success": sum(ok(H[c]) for c in second), "agent_fa": sum(fa(H[c]) for c in second),
                                 "search_share_of_success": round(sum(ok(L[c]) for c in first) / max(1, sum(ok(H[c]) for c in hv)), 3)}

    # ---------------------------------------------------------- RQ5: LLM vs no LLM, and Corollary 3.19
    m = paired("QLScout", L, "QLScout-NoLLM", N, lv)
    lost = sorted(c for c in lv if ok(N[c]) and not ok(L[c]))
    gained = sorted(c for c in lv if ok(L[c]) and not ok(N[c]))
    big = O["x3_b80_nollm"]
    lost_detail = []
    for c in lost:
        x = L[c]
        lost_detail.append({"cve": c, "llm_status": x["status"], "llm_minutes": round((x.get("sec") or 0) / 60, 1),
                            "nollm_minutes": round((N[c].get("sec") or 0) / 60, 1),
                            "time_limit": (x.get("sec") or 0) >= 115 * 60})
    g_in_big = [c for c in gained if c in big]
    res["rq5_llm"] = {**m, "gained": gained, "lost": lost, "lost_detail": lost_detail,
                      "false_accepts": paired("QLScout", L, "QLScout-NoLLM", N, lv, fa),
                      "corollary_3_19": {"claim": "cases solved with the LLM are solved by the frontier alone under a large budget",
                                         "gained_with_budget80_run": len(g_in_big),
                                         "gained_solved_by_nollm_budget80": sorted(c for c in g_in_big if ok(big[c])),
                                         "gained_not_solved_by_nollm_budget80": sorted(c for c in g_in_big if not ok(big[c]))}}

    # budget runs and LLM roles against their base on the same CVEs
    fam = {}
    for r, base in (("x3_b10_nollm", N), ("x3_b20_nollm", N), ("x3_b80_nollm", N), ("x3_b10_llm", L), ("x3_b20_llm", L),
                    ("x3_b80_llm", L), ("l2_analyst", L), ("l3_modeler", L), ("l4_proposer", L)):
        cv = [c for c in java if c in O[r] and c in base]
        fam[r] = paired(r, O[r], "base", base, cv)
    res["rq3_rq5_budget_roles"] = with_holm(fam)

    # ---------------------------------------------------------- RQ4 ablations (paired, Holm)
    fam = {}
    for r, base in (("abl_a1", N), ("abl_a2", N), ("abl_a3", N), ("abl_a6c", N), ("abl_a7l1", N), ("abl_a7l2", N),
                    ("abl_a13", N), ("b7_s1", N), ("b7_s2", N), ("b7_s3", N), ("b11", L), ("b6", L),
                    ("abl_c1", N), ("abl_c2", N), ("abl_c3", N), ("abl_c4", N), ("abl_nobar2", N)):
        cv = [c for c in java if c in O[r] and c in base]
        fam[r] = paired(r, O[r], "full", base, cv)
        fam[r]["fa"] = paired(r, O[r], "full", base, cv, fa)
    res["rq4_ablation"] = with_holm(fam)

    # ---------------------------------------------------------- model sensitivity: Flash vs Pro on the common CVEs
    reps = {m: [O[f"{m}_r{i}"] for i in (1, 2, 3)] for m in ("l7_small", "l7_strong")}
    cs = {m: {c for c in java if all(c in r for r in rs)} for m, rs in reps.items()}
    common = sorted(cs["l7_small"] & cs["l7_strong"])
    maj = {m: {c: sum(ok(r[c]) for r in rs) >= 2 for c in common} for m, rs in reps.items()}
    res["rq5_models"] = {"flash_cves": len(cs["l7_small"]), "pro_cves": len(cs["l7_strong"]), "common": len(common),
                         "per_rep_common": {m: [sum(ok(r[c]) for c in common) for r in rs] for m, rs in reps.items()},
                         "majority_vote": paired("Flash", lambda c: maj["l7_small"][c], "Pro", lambda c: maj["l7_strong"][c], common, bool)}

    # ---------------------------------------------------------- RQ2 / G3: H6 label and renaming invariance
    g = json.load(open(os.path.join(RES, "g3_final.json")))
    t, f = g["QLScout (H6=True)"]["x2a"], g["QLScout (H6=False)"]["x2a"]
    res["h6_renaming"] = {"H6=true": wilson(t["inv"], t["n"]), "H6=false": wilson(f["inv"], f["n"]),
                          **fisher(t["inv"], t["n"] - t["inv"], f["inv"], f["n"] - f["inv"])}
    tj, fj = g["QLScout (H6=True)"]["x2a_lang"]["java"], g["QLScout (H6=False)"]["x2a_lang"]["java"]
    res["h6_renaming_java"] = fisher(tj["inv"], tj["n"] - tj["inv"], fj["inv"], fj["n"] - fj["inv"])
    ch = g.get("_x2a_rescore_changed", {})
    res["x2a_python_rescored"] = {"units": len(ch), "false_to_true": sum(v == [False, True] for v in ch.values()),
                                  "true_to_false": sum(v == [True, False] for v in ch.values()),
                                  "by_method": dict(Counter(k.split("/")[1] for k in ch))}

    # ---------------------------------------------------------- contamination: split by CVE year
    def year(c):
        return int(c.split("-")[1])

    yr = {}
    for label, sel in (("<=2023", lambda y: y <= 2023), ("2024", lambda y: y == 2024), (">=2025", lambda y: y >= 2025)):
        cv = [c for c in hv if sel(year(c))]
        yr[label] = {"n": len(cv), **{n: sum(ok(d.get(c)) for c in cv) for n, d in
                                      (("QLScout+Agent", H), ("QLScout", L), ("QLScout-NoLLM", N), ("QLCoder", QL))}}
    cv25 = [c for c in hv if year(c) >= 2025]
    res["by_cve_year"] = {"groups": yr,
                          ">=2025 QLScout+Agent vs QLCoder": paired("QLScout+Agent", H, "QLCoder", QL, cv25),
                          ">=2025 vs <=2024, QLScout+Agent": fisher(sum(ok(H[c]) for c in cv25), len(cv25) - sum(ok(H[c]) for c in cv25),
                                                                     sum(ok(H[c]) for c in hv if year(c) < 2025),
                                                                     sum(not ok(H[c]) for c in hv if year(c) < 2025))}

    json.dump(rnd(res), open(args.out, "w"), indent=1)
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
