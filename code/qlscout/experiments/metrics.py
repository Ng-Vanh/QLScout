from __future__ import annotations

import json
import math
import os

from .. import config

# USD per million tokens (input, output) at run time; edit when the provider's prices change.
PRICES = {"deepseek-flash": (0.27, 1.10), "deepseek-v4-flash": (0.27, 1.10), "deepseek-v4-pro": (0.55, 2.19), "deepseek-chat": (0.27, 1.10)}

RESIDUAL_KINDS = ("R2", "R2f", "R3", "R5", "RS1", "RV", "Rq")
ORIGINS = ("knowledge", "fact", "analyst", "modeler", "proposer", "frontier", "grammar", "llm", "relax", "refine")


def _load(path: str, default=None):
    if not os.path.isfile(path):
        return default
    with open(path) as f:
        return json.load(f)


def _agents(path: str) -> list[dict]:
    if not os.path.isfile(path):
        return []
    out = []
    for line in open(path):
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def _origin(o: str) -> str:
    o = o or ""
    head = o.split(":")[0]
    if head == "llm":
        role = o.split(":")[1] if ":" in o else ""
        return role if role in ("analyst", "modeler", "proposer") else "llm"
    return head if head in ORIGINS else (head or "unknown")


def case_row(run: str, cve: str) -> dict | None:
    d = os.path.join(config.case_dir(cve), "runs", run) if run else config.case_dir(cve)
    res = _load(os.path.join(d, "result.json"))
    if res is None:
        return None
    log = _load(os.path.join(d, "log.json"), []) or []
    ag = _agents(os.path.join(d, "agents.jsonl"))
    gt = _load(os.path.join(d, "gt.json"), {}) or {}
    space = {a["id"]: a for a in (_load(os.path.join(d, "space.json"), []) or []) if isinstance(a, dict) and "id" in a}
    sol = res.get("solution") or {}
    ver = sol.get("verified") or {}
    status = res.get("status")
    summary = res.get("summary") or ""
    row = {"run": run, "cve": cve, "lang": res.get("lang"), "status": status, "baseline": res.get("baseline", ""),
           "mechanism": ("removal" if sol and not sol.get("b") else "guard") if sol else "",
           "summary": summary[:200]}

    # --- effectiveness (M1-M4 via T1)
    for k in ("Success", "Precision", "FDR", "Recall", "F1", "gt_recall", "F1_gt", "vuln_num_results",
              "vuln_recall_method", "fixed_recall_method", "fixed_num_results"):
        if k in gt:
            row[k] = gt[k]
    row["M1"] = bool(gt.get("Success")) if gt else (False if status != "accepted" else None)
    row["M2"] = bool(status == "accepted" and gt.get("Success")) if (gt or status != "accepted") else None
    row["M5_accepted"] = status == "accepted"

    # --- query quality
    row["M6_alerts_old"] = ver.get("alerts_old", res.get("alerts_old"))
    row["M9_H6"] = ver.get("H6")
    row["E1_jaccard_old"] = ver.get("E1_jaccard_old")  # M19

    # --- cost
    runs = res.get("codeql_runs")
    fact = res.get("fact_runs") or 0
    verify = sum(1 for e in log if e.get("kind") == "verify") * 2
    row.update({"M10_runs": runs, "M10_fact": fact, "M10_verify": verify,
                "M10_search": (runs - fact - verify) if isinstance(runs, int) else None,
                "M11_seconds": res.get("seconds")})
    for fam, n in (res.get("budget_spent") or {}).items():
        row[f"M10_fam_{fam}"] = n
    pin = sum((a.get("usage") or {}).get("prompt_tokens", 0) for a in ag)
    pout = sum((a.get("usage") or {}).get("completion_tokens", 0) for a in ag)
    if res.get("usage"):
        pin, pout = pin or res["usage"].get("prompt_tokens", 0), pout or res["usage"].get("completion_tokens", 0)
    model = next((a.get("model") for a in ag if a.get("model")), res.get("model"))
    price = PRICES.get(model or "", (None, None))
    row.update({"M12_calls": len(ag), "M12_tok_in": pin, "M12_tok_out": pout, "model": model,
                "M12_usd": round((pin * price[0] + pout * price[1]) / 1e6, 4) if price[0] is not None else None})
    timeouts = [e for e in log if e.get("kind") == "timeout"]
    row["M23_cost_refusal"] = status == "refused" and (summary.startswith("cost:") or "timeout" in summary)
    row["M23_timeouts_absorbed"] = len(timeouts)

    # --- convergence
    its = [e for e in log if e.get("kind") == "iteration"]
    incs = [e for e in log if e.get("kind") == "incumbent"]
    row["M13a_iter_to_incumbent"] = incs[0]["it"] if incs else math.inf
    if incs and "runs" in incs[0]:  # absolute counter of the case's CodeQL wrapper, which also counted the facts
        row["M13b_runs_to_incumbent"] = incs[0]["runs"] - fact
    elif incs:
        row["M13b_runs_to_incumbent"] = sum(e.get("runs", 0) for e in its if e["it"] <= incs[0]["it"])
    row["iterations"] = len(its)
    # M28: the incumbent never gets worse under the lexicographic objective (Proposition 12)
    fs = [tuple(e["f"]) for e in incs if e.get("f")]
    row["M28_monotonicity_violations"] = sum(1 for a, b in zip(fs, fs[1:]) if b <= a) if fs else None
    # M24 / M14: components of the final solution outside the initial region, and how often they were in a batch
    sol_ids = set((sol.get("ids") or {}).get("S", []) + (sol.get("ids") or {}).get("K", []))
    if (sol.get("ids") or {}).get("b"):
        sol_ids.add(sol["ids"]["b"])
    initial = {"knowledge", "fact", "analyst", "modeler"}
    late = [i for i in sol_ids if i in space and _origin(space[i].get("origin")) not in initial]
    row["M24_m"] = len(late) if sol_ids else None
    chooses = [e for e in log if e.get("kind") == "choose"]
    if incs and late:
        # an applied batch whose atoms entered the incumbent is credited `in_incumbent` one iteration later
        first = incs[0]["it"]
        hit = sum(1 for e in its if e["it"] <= first and any(c.get("in_incumbent") for c in e.get("credit") or []))
        row["M14_eps"] = round(hit / max(first, 1), 3)
    # --- strategy diagnostics
    open_r = res.get("residuals_open") or []
    for k in RESIDUAL_KINDS:
        row[f"M15_open_{k}"] = sum(1 for r in open_r if r.get("kind") == k)
    gen_c, gen_s, pruned = {}, {}, {}
    for e in chooses:
        for k, v in (e.get("by_candidates") or {}).items():
            gen_c[k] = gen_c.get(k, 0) + v
        for k, v in (e.get("by_chosen") or {}).items():
            gen_s[k] = gen_s.get(k, 0) + v
        for k, v in (e.get("pruned_why") or {}).items():
            pruned[k] = pruned.get(k, 0) + v
    rewarded = {}
    for e in its:
        for c in e.get("credit") or []:
            if c.get("reward"):
                fam = c.get("cand", "").split(":")[0]
                rewarded[fam] = rewarded.get(fam, 0) + 1
    row["M16_candidates_by"] = gen_c
    row["M16_chosen_by"] = gen_s
    row["M16_rewarded_family"] = rewarded
    row["M17_pruned"] = pruned
    row["M17_pruned_total"] = sum(pruned.values()) if pruned else sum(e.get("n_pruned", len(e.get("pruned", []))) for e in chooses)
    lv = res.get("levels") or {}
    row.update({"M18_level": lv.get("level"), "M18_radius": lv.get("radius"), "T": lv.get("T", res.get("T")),
                "M18_certificates": sum(1 for e in log if e.get("kind") == "escalate" and e.get("certificate")),
                "M18_escalations": sum(1 for e in log if e.get("kind") == "escalate")})
    if sol_ids:
        orig = {}
        for i in sol_ids:
            o = _origin(space.get(i, {}).get("origin", ""))
            orig[o] = orig.get(o, 0) + 1
        row["M27_origin"] = orig
    row["llm_used"] = bool(ag)
    return row


def run_rows(run: str, cves: list[str]) -> list[dict]:
    return [r for r in (case_row(run, c) for c in cves) if r is not None]


def summarize(rows: list[dict]) -> dict:
    """Aggregates for one run over a case list (denominator = number of cases, missing results count as failures)."""
    n = len(rows)
    if not n:
        return {"n": 0}

    def rate(k):
        v = [bool(r.get(k)) for r in rows]
        return round(sum(v) / n, 4)

    acc = [r for r in rows if r["status"] == "accepted"]
    scored = [r for r in acc if r.get("Success") is not None]
    out = {"n": n, "M5": rate("M5_accepted"), "accepted": len(acc),
           "M1": rate("M1") if any("Success" in r for r in rows) else None,
           "M2": rate("M2") if any("Success" in r for r in rows) else None,
           "M3_false_accept": round(sum(1 for r in scored if not r["Success"]) / len(scored), 4) if scored else None,
           "M4_F1": _mean([r.get("F1") for r in acc]), "M4_F1_gt": _mean([r.get("F1_gt") for r in acc]),
           "M6_median": _q([r.get("M6_alerts_old") for r in acc], 0.5), "M6_p90": _q([r.get("M6_alerts_old") for r in acc], 0.9),
           "M9_H6": _mean([1.0 if r.get("M9_H6") else 0.0 for r in acc if r.get("M9_H6") is not None]),
           "M10_median": _q([r.get("M10_runs") for r in rows], 0.5), "M11_median": _q([r.get("M11_seconds") for r in rows], 0.5),
           "M11_p90": _q([r.get("M11_seconds") for r in rows], 0.9),
           "M12_tokens_median": _q([(r.get("M12_tok_in") or 0) + (r.get("M12_tok_out") or 0) for r in rows], 0.5),
           "M12_usd_total": round(sum(r.get("M12_usd") or 0 for r in rows), 2),
           "M13a_median": _q([r.get("M13a_iter_to_incumbent") for r in acc], 0.5),
           "M23": rate("M23_cost_refusal"),
           "M28_violations": sum(r.get("M28_monotonicity_violations") or 0 for r in rows),
           "E1_below_1": sum(1 for r in acc if (r.get("E1_jaccard_old") or 1) < 1)}
    return out


def _clean(xs):
    return sorted(x for x in xs if isinstance(x, (int, float)) and not (isinstance(x, float) and math.isinf(x)))


def _mean(xs):
    v = _clean(xs)
    return round(sum(v) / len(v), 4) if v else None


def _q(xs, q):
    v = _clean(xs)
    if not v:
        return None
    i = min(int(math.ceil(q * len(v))) - 1, len(v) - 1)
    return v[max(i, 0)]
