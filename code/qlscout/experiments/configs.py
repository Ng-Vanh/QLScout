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



def _rgx(run, exp, sets, set_=(), no_llm=False, env=None, reps=1, ready=True, prio=5, note="", cves=None):
    return {"run": run, "exp": exp, "sets": list(sets), "set": list(set_), "no_llm": no_llm, "env": env or {},
            "reps": reps, "ready": ready, "prio": prio, "note": note, "cves": cves}


def _bl(bid, exp, sets, prio=5, reps=1):
    spec = REGISTRY[bid]
    return {"run": bid.lower(), "exp": exp, "sets": list(sets), "baseline": bid, "llm": spec.get("llm", False),
            "reps": reps, "ready": True, "prio": prio, "note": spec["name"]}


def all_configs() -> list[dict]:
    """The ~25 core configurations (priority = wave)."""
    C = []
    # ---- prio 0, Wave 0: B1 for D-test-P (Java B1 ran inside the stage-A database jobs)
    C += [_bl("B1", "G1,G8", ["testp"], prio=0)]
    # ---- prio 1, Wave 1: G1 (main results, Path 1 on by default) + G2/G8 baselines
    C += [_rgx("main_nollm", "G1", ["test", "testp", "dev"], no_llm=True, prio=1),
          _rgx("main_llm", "G1", ["test", "testp", "dev"], prio=1),
          _bl("B5", "G1,G8", ["test", "testp", "dev"], prio=1),
          _bl("B9", "G2,G8", ["j60", "testp"], prio=1),
          _bl("B4", "G2,G8", ["j60", "testp"], prio=1),
          _bl("B10", "G2,G8", ["j60", "testp"], prio=1),
          _rgx("b6", "G2,G8", ["j60", "testp"], REGISTRY["B6"]["set"], prio=1, note="QLScout-Min"),
          _rgx("b11", "G2,G4", ["j60", "testp"], REGISTRY["B11"]["set"], prio=1, note="QLScout-OneShot")]
    # ---- prio 2, Wave 2: Path 2 (B12 on the cases main_llm refuses; B12b offline from main_llm + b10)
    C += [_bl("B12", "G2,G4,G8", ["j60", "testp"], prio=2),
          _bl("B12b", "G4", ["j60"], prio=4)]  # direct NoCert run only if the offline B12b is contested
    # ---- prio 2: G4 search ablations and G5 constraint ablations, no LLM, all 57 J60 cases
    g4 = {"abl_a1": ["use_hard_prune=false"], "abl_a2": ["use_frontier=false"], "abl_a3": ["proposals_k=1", "max_batch=1"],
          "abl_a6c": ["descend=false", "descend_exact=false"], "abl_a7l1": ["level_max=1"],
          "abl_nobar2": ["use_composite_barrier=false", "use_cmp_ops=false"]}
    C += [_rgx(run, f"G4:{run}", ["j60"], st, no_llm=True, prio=2) for run, st in g4.items()]
    C += [_rgx(f"b7_s{s}", "G4", ["j60"], ["scheduler=random", f"seed={s}"], no_llm=True, prio=2, note="random scheduler")
          for s in REGISTRY["B7"]["seeds"]]
    g5 = {"abl_c1": ["use_h4=false"], "abl_c2": ["use_h5=false"], "abl_c3": ["fp_budget=100000"], "abl_c4": ["use_verify=false"]}
    C += [_rgx(run, f"G5:{run}", ["j60"], st, no_llm=True, prio=2) for run, st in g5.items()]
    # ---- G3 generalization: scripts over accepted queries (experiments/generalize.py), not RGX configurations
    C += [_rgx(run, "G3", ["j60", "testp"], ready=False, prio=2, note="experiments/generalize.py")
          for run in ("x2a_rename", "x2b_temporal", "x2c_cross")]
    # ---- prio 3, Wave 3: G6 role ablation and cross-model, G7 budget curve
    C += [_rgx(f"l{i}_{r}", "G6", ["j60"], [f"llm_roles={r}"], prio=3) for i, r in ((2, "analyst"), (3, "modeler"), (4, "proposer"))]
    C += [_rgx("q20xm_nollm", "G6", ["qlxm20"], no_llm=True, prio=3)]
    for tag, env in {"small": {}, "strong": {"LLM_MODEL": "deepseek-v4-pro"},
                     "open": {"LLM_MODEL": "qwen3-coder", "LLM_BASE_URL": "${OPEN_LLM_BASE_URL}"}}.items():
        C.append(_rgx(f"l7_{tag}", "G6", ["qlxm20"], env=env, reps=3, prio=3, ready=tag != "open",
                      note="open model needs an endpoint (OPEN_LLM_BASE_URL)"))
    for b in (10, 20, 80):  # B=40 is main_*
        C += [_rgx(f"x3_b{b}_nollm", "G7", ["j60"], [f"budget={b}"], no_llm=True, prio=3),
              _rgx(f"x3_b{b}_llm", "G7", ["j60"], [f"budget={b}"], prio=3)]
    # ---- prio 4: appendix, only with spare time
    C += [_rgx("x9_fp_budget_50", "X9", ["j60"], ["fp_budget=50"], no_llm=True, prio=4),
          _rgx("x9_radius_2", "X9", ["j60"], ["radius_max=2"], no_llm=True, prio=4)]
    return C


def phase0_configs() -> list[dict]:
    """Pre-flight checks of Phase 0 (PF-1b, PF-1d, PF-7) on the development sets. Run names carry a `p0_` prefix so
    that they never overwrite the main runs; B-runners write runs/<bid>, so their smoke cases are dev cases only."""
    return [_rgx("p0_main_llm", "PF-1b", ["dev"], prio=0, note="tokens/case after T1-T4; no lost dev case"),
            _rgx("p0_main_nollm", "PF-1d", ["dev"], no_llm=True, prio=0, note="Path 1 on, no LLM"),
            _rgx("p0_nobar2", "PF-1d", ["dev"], ["use_composite_barrier=false", "use_cmp_ops=false"], no_llm=True, prio=0,
                 note="Path 1 off: what composite/comparison barriers add on dev")]


def by_run() -> dict:
    return {c["run"]: c for c in all_configs() + phase0_configs()}
