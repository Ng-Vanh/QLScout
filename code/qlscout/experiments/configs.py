from __future__ import annotations

from .baselines import REGISTRY

CASESETS = {
    "smoke": ["smoke_java.json"],
    "devj": ["dev_java.json"],
    "dev": ["dev_java.json", "dev_python.json"],
    "j60": ["test_j60.json"],
    "test": ["test_java.json"],
    "testp": ["test_python.json"],  # D-test-P (X7b)
    "qlabl20": ["qlabl20.json"],
    "qlxm20": ["qlxm20.json"],
}

NOLLM_SETS = ["dev", "j60"]  # X4/X9 are run without LLM (deterministic, no tokens)


def _rgx(run, exp, sets, set_=(), no_llm=False, env=None, reps=1, ready=True, prio=5, note="", cves=None):
    return {"run": run, "exp": exp, "sets": list(sets), "set": list(set_), "no_llm": no_llm, "env": env or {},
            "reps": reps, "ready": ready, "prio": prio, "note": note, "cves": cves}


def _bl(bid, exp, sets, prio=5, reps=1):
    spec = REGISTRY[bid]
    return {"run": bid.lower(), "exp": exp, "sets": list(sets), "baseline": bid, "llm": spec.get("llm", False),
            "reps": reps, "ready": True, "prio": prio, "note": spec["name"]}


def all_configs() -> list[dict]:
    C = []
    # ---- X1 / L1 (main runs, once after freeze); priority 1
    C += [_rgx("main_nollm", "X1,X5:L1,X7b", ["test", "testp", "dev"], no_llm=True, prio=1),
          _rgx("main_llm", "X1,X7b", ["test", "testp", "dev"], prio=1, reps=1)]
    # ---- baselines on the full test set (cheap ones first)
    C += [_bl("B1", "X1,X2d,X10,X7b", ["test", "testp", "dev"], prio=0),   # no RGX code needed: runs before the freeze
          _bl("B5", "X1,X7b", ["test", "testp", "dev"], prio=1),
          _bl("B9", "X1,X5,X7b", ["j60", "test", "testp"], prio=2),
          _bl("B4", "X1,X2,X3,X7b", ["j60", "testp"], prio=1),
          _bl("B10", "X4,X5,X8,X7b", ["j60", "testp"], prio=1)]
    b6 = REGISTRY["B6"]["set"]
    C += [_rgx("b6", "X1,X7b", ["test", "testp", "dev"], b6, no_llm=False, prio=1, note="minimal RGX"),
          _rgx("b11", "X4", ["j60", "dev"], REGISTRY["B11"]["set"], prio=1, note="one-shot spec + exploit")]
    C += [_rgx(f"b7_s{s}", "X4,X6:E-H3a", ["dev", "j60"], ["scheduler=random", f"seed={s}"], no_llm=True, prio=2,
               note="blind generator") for s in REGISTRY["B7"]["seeds"]]
    C += [_rgx("b8", "X6:E-T2", ["devj"], REGISTRY["B8"]["set"], no_llm=True, prio=4, note="exhaustive, small cases")]

    # ---- X4 ablations (no LLM on dev + j60; A2/A3 also with LLM). prio 2 = reduced set of
    abl = {
        "A1": (["use_hard_prune=false"], 2), "A2": (["use_frontier=false"], 2), "A3": (["proposals_k=1", "max_batch=1"], 2),
        "A4a": (["ucb_c=0"], 3), "A4b": (["use_priors=false"], 3), "A5": (["improve_rounds=0"], 3),
        "A6a": (["descend=false"], 3), "A6b": (["descend_exact=false"], 3), "A6c": (["descend=false", "descend_exact=false"], 2),
        "A7l1": (["level_max=1"], 2), "A7l2": (["level_max=2"], 2), "A8": (["iter_min_budget=40"], 3),
        "A9a": (["relax=false"], 3), "A9b": (["generalize=false"], 3), "A9c": (["generalize_support=false"], 3),
        "A10a": (['t_levels=["T0"]'], 3), "A11": (["stagnation_k=1000"], 3), "A12": (["refine=false"], 3),
        "A13": (["frontier_r3_sources=false"], 2), "A14": (["barrier_pairs=1000"], 3),
    }
    for aid, (s, prio) in abl.items():
        C.append(_rgx(f"abl_{aid.lower()}", f"X4:{aid}", NOLLM_SETS, s, no_llm=True, prio=prio))
    for aid in ("A2", "A3"):
        C.append(_rgx(f"abl_{aid.lower()}_llm", f"X4:{aid}", ["j60"], abl[aid][0], prio=3))
    C += [_rgx("abl_a15", "X4:A15", NOLLM_SETS, ["rollback=false"], no_llm=True, ready=False),
          _rgx("abl_a16", "X4:A16", NOLLM_SETS, ["certificate=false"], no_llm=True, ready=False)]
    # QLCoder-comparable ablations on the 20 ablation CVEs (Table 4b)
    for aid in ("A2", "A3", "A6c", "A7l1"):
        C.append(_rgx(f"q20_{aid.lower()}", f"X4:4b:{aid}", ["qlabl20"], abl[aid][0], prio=3))
    C += [_rgx("q20_full", "X4:4b", ["qlabl20"], prio=3), _rgx("q20_l1", "X4:4b:L1", ["qlabl20"], no_llm=True, prio=3)]
    # constraints (part C)
    C += [_rgx("abl_c3", "X4:C3", NOLLM_SETS, ["fp_budget=100000"], no_llm=True, prio=3)]
    C += [_rgx(f"abl_{c.lower()}", f"X4:{c}", NOLLM_SETS, [f"constraints=-{c}"], no_llm=True, ready=False)
          for c in ("C1", "C2", "C5")]
    C += [_rgx("abl_c4", "X4:C4", NOLLM_SETS, ["verify=false"], no_llm=True, ready=False)]

    # ---- X5 LLM roles / models (3 repetitions each)
    C += [_rgx(f"l{i}", f"X5:L{i}", ["dev", "j60"], [f"llm_roles={r}"], reps=3, ready=False)
          for i, r in ((2, "analyst"), (3, "modeler"), (4, "proposer"))]
    C += [_rgx("l5", "X5:L5", ["dev", "j60"], ["proposer_residual_tools=false"], reps=3, ready=False),
          _rgx("l6", "X5:L6", ["dev", "j60"], env={"LLM_MAX_RETRIES": "0"}, reps=3, prio=3),
]  # the variance of the default model is l7_small (3 repetitions)
    for tag, env in {"small": {}, "strong": {"LLM_MODEL": "deepseek-v4-pro"},
                     "open": {"LLM_MODEL": "qwen3-coder", "LLM_BASE_URL": "${OPEN_LLM_BASE_URL}"}}.items():
        C.append(_rgx(f"l7_{tag}", "X5:L7", ["dev", "j60", "qlxm20"], env=env, reps=3, prio=2,
                      ready=tag != "open", note="open model needs an endpoint (OPEN_LLM_BASE_URL)"))
    C += [_rgx(f"l8_{lvl}", "X5:L8", ["j60"], env={"LLM_REASONING_EFFORT": lvl}, prio=4) for lvl in ("low", "high")]
    C += [_rgx("q20xm_l1", "X5:5c", ["qlxm20"], no_llm=True, prio=2)]

    # ---- X3 anytime curve; X7a levels are A7; X9 sensitivity (no LLM)
    for b in (10, 20, 80):  # B=40 is main_*
        C += [_rgx(f"x3_b{b}_nollm", "X3", ["j60"], [f"budget={b}"], no_llm=True, prio=2),
              _rgx(f"x3_b{b}_llm", "X3", ["j60"], [f"budget={b}"], prio=3)]
    C += [_rgx("x5_b120_nollm", "X5:H5a", ["dev", "j60"], ["budget=120", "iterations=24"], no_llm=True, prio=3)]
    sens = {"ucb_c": [0, 0.25, 1, 2], "fp_budget": [5, 10, 50], "radius_max": [0, 2], "barrier_pairs": [1, 2, 8],
            "exact_max": [4, 32], "iterations": [4, 16], "query_timeout": [600, 2400]}
    for k, vals in sens.items():
        for v in vals:
            C.append(_rgx(f"x9_{k}_{str(v).replace('.', 'p')}", "X9", NOLLM_SETS, [f"{k}={v}"], no_llm=True, prio=4))
    C += [_rgx(f"x9_proposals_k_{v}", "X9", ["j60"], [f"proposals_k={v}"], prio=4) for v in (1, 3, 8)]
    # ---- case study CS1
    C += [_rgx("cs1_a", "CS1", ["devj"], no_llm=True, prio=1, cves=["CVE-2022-45206"]),
          _rgx("cs1_b", "CS1", ["devj"], ["frontier_r3_sources=false", "budget=120", "iterations=24"], no_llm=True, prio=1,
               cves=["CVE-2022-45206"])]
    return C


def by_run() -> dict:
    return {c["run"]: c for c in all_configs()}
