from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from qlscout.budget import BudgetExceeded, BudgetLedger, IterationBudget
from qlscout.evidence import NONE, Tensor
from qlscout.exploit import ExploitResult, judge, phase_barriers
from qlscout.lang import get as get_adapter
from qlscout.lang.forms import FormRegistry
from qlscout.model import Atom, Candidate, Case, Residual, Space
from qlscout.params import SearchParams
from qlscout.scheduler import Scheduler, Stats

SRC = Atom("src", "threat", {"name": "remote"})
SNK = Atom("snk", "kind", {"name": "path-injection"})


class FakeCQ:
    def __init__(self):
        self.runs = 0


class FakeRunner:
    """Fills the tensor from a barrier model: blocks(side, atom) -> bool. Each call costs one run per side."""

    def __init__(self, cq, tensor, blocks):
        self.cq, self.tensor, self.blocks = cq, tensor, blocks

    def evaluate_both(self, T, srcs, snks, bars, with_none=True, tag=""):
        for side in ("old", "new"):
            todo = [b for b in bars if not self.tensor.known(side, T, b.id, [SRC.id], [SNK.id])]
            if not todo:
                continue
            self.cq.runs += 1
            for b in todo:
                rows = [] if self.blocks(side, b) else [[b.id, SRC.id, SNK.id, "a.py:1", "a.py:9", "true", "true", "m.f"]]
                self.tensor.add_run(side, T, [b.id], [SRC.id], [SNK.id], rows)


def make_ctx(facts=None, params=None, blocks=None, lang="python"):
    from qlscout.search import Ctx

    cq = FakeCQ()
    t = Tensor()
    for side in ("old", "new"):  # b = none: the vulnerable flow touches the changed code on both versions
        t.add_run(side, "T0", [NONE], [SRC.id], [SNK.id], [[NONE, SRC.id, SNK.id, "a.py:1", "a.py:9", "true", "true", "m.f"]])
    p = params or SearchParams()
    space = Space()
    space.add(SRC)
    space.add(SNK)
    ad = get_adapter(lang)
    runner = FakeRunner(cq, t, blocks or (lambda side, b: False))
    ctx = Ctx(Case(cve="TOY", lang=lang, repo="x", fix_commits=["0"]), ad, cq, runner, space, facts or {"old": {}, "new": {}},
              p, BudgetLedger(cq, p.budget, p.verify_reserve, p.iter_min_budget), forms=FormRegistry())
    ad.registry = ctx.forms
    return ctx


# ------------------------------------------------------------------ tensor v2 (Y3)
def test_tensor_v2_touch_relations_and_units():
    t = Tensor()
    t.add_run("old", "T0", [NONE], ["s"], ["k"], [
        [NONE, "s", "k", "a:1", "a:9", "false", "true", ""],      # reaches a call of the changed code only
        [NONE, "s", "k", "a:2", "a:8", "true", "true", "m.f,m.g"],
    ])
    t.add_run("old", "T0", ["b1"], ["s"], ["k"], [["b1", "s", "k", "a:1", "a:9", "true"]])  # v1 row
    assert {x[2] for x in t.paths("old", "T0", NONE, ["s"], ["k"])} == {False, True}
    assert all(x[2] for x in t.paths("old", "T0", NONE, ["s"], ["k"], chi="arg"))
    assert t.touched("old", "T0", NONE, ["s"], ["k"]) == {"m.f", "m.g"}
    assert t.paths("old", "T0", "b1", ["s"], ["k"], chi="arg") == {("a:1", "a:9", True)}


# ------------------------------------------------------------------ budget ledger (Y9)
def test_ledger_iteration_share_and_reserve():
    cq = FakeCQ()
    led = BudgetLedger(cq, budget=20, reserve=4, iter_min=3)
    s = led.begin_iteration(iters_left=4)
    assert s == 4  # (20 - 4) // 4
    cq.runs = 4
    with pytest.raises(IterationBudget):
        led.check()
    led.check(verifying=True)  # verification ignores the iteration share
    led.end_iteration()
    cq.runs = 16
    with pytest.raises(BudgetExceeded):
        led.check()
    led.check(verifying=True)
    cq.runs = 20
    with pytest.raises(BudgetExceeded):
        led.check(verifying=True)


# ------------------------------------------------------------------ descend (A4)
def _checks(ops):
    return [["f.py:3:1", "call", "op", "v", o, "m.f"] for o in ops]


def test_descend_finds_barrier_when_most_specific_atom_fails_h3():
    # fewer ops = the atom matches more nodes; only a single-op atom blocks the fixed version,
    # no atom blocks the vulnerable version (the check is absent there)
    blocks = lambda side, b: side == "new" and len(b.params.get("ops", [])) <= 1  # noqa: E731
    facts = {"old": {"calls": []}, "new": {"checks": _checks(["a", "b", "c"]), "calls": []}}
    ctx = make_ctx(facts, blocks=blocks)
    xr = ExploitResult()
    feas = phase_barriers(ctx, {(SRC.id, SNK.id)}, xr)
    assert feas and all(len(ctx.space.atoms[f["b"]].params["ops"]) == 1 for f in feas)

    p = SearchParams()
    p.descend = False
    p.descend_exact = False
    ctx2 = make_ctx(facts, params=p, blocks=blocks)
    assert phase_barriers(ctx2, {(SRC.id, SNK.id)}, ExploitResult()) == []
    # descend-exact alone finds the single-op barriers in one batch (Lemma 2)
    p3 = SearchParams()
    p3.descend = False
    ctx3 = make_ctx(facts, params=p3, blocks=blocks)
    feas3 = phase_barriers(ctx3, {(SRC.id, SNK.id)}, ExploitResult())
    assert feas3 and any(e["kind"] == "descend_exact" and e["found"] for e in ctx3.log)
    assert xr.barrier_fail  # failures are recorded for the residual R3


# ------------------------------------------------------------------ Proposition 10 (hard prune)
def test_prop10_prunes_T_when_only_R3_is_open():
    from qlscout.analysis import hard_prune

    ctx = make_ctx()
    T = Candidate("T", 1, ["T1"], ["R3:x|y"], by="llm", rel=1)
    kept, pruned = hard_prune(ctx, [T], [Residual("R3:x|y", "R3")])
    assert not kept and "Proposition 10" in pruned[0][1]
    kept, _ = hard_prune(ctx, [T], [Residual("R2", "R2"), Residual("R3:x|y", "R3")])
    assert kept == [T]
    ctx.T = "T2"
    kept, pruned = hard_prune(ctx, [T], [Residual("R2", "R2")])
    assert not kept and "highest" in pruned[0][1]


# ------------------------------------------------------------------ residuals and frontier (Y4)
def test_residuals_R2_lists_untouched_changed_units():
    from qlscout.analysis import residuals

    facts = {"old": {"delta": [["m.f", "a.py", 1, 5], ["m.g", "a.py", 6, 9]]}, "new": {}}
    ctx = make_ctx(facts)
    R = residuals(ctx, ExploitResult())  # nothing viable
    r2 = next(r for r in R if r.kind == "R2")
    assert r2.where["untouched"] == ["m.g"]


def test_residuals_R3_for_guard_pair_without_barrier():
    from qlscout.analysis import residuals

    ctx = make_ctx()
    xr = ExploitResult(viable={(SRC.id, SNK.id)}, guard={(SRC.id, SNK.id)}, barrier_fail={(SRC.id, SNK.id): {"b": "H3"}})
    R = residuals(ctx, xr)
    assert [r.kind for r in R] == ["R3"] and R[0].where["failed_by"] == {"H3": 1}


def test_frontier_enumerates_sinks_sources_and_forms_by_level():
    from qlscout.analysis import frontier

    facts = {"old": {"calls": [["os.open", 0, 1, "a.py", 3, "m.f"]], "delta_params": [["m.f", 1, "path"]],
                     "delta": [["m.f", "a.py", 1, 5]],
                     "callgraph": [["m.f", "shutil.copy", "external", 2, 1]]},
             "new": {"delta": [["m.f", "a.py", 1, 5]]}}
    ctx = make_ctx(facts)
    R = [Residual("R2", "R2")]
    c0 = frontier(ctx, R, radius=0, level=1)
    shorts = {c.short() for c in c0}
    assert "atom:api_arg:os.open#0" in shorts and "atom:param_of:m.f#1" in shorts
    assert not any("shutil" in s for s in shorts)
    c1 = frontier(ctx, R, radius=1, level=1)
    assert any("shutil.copy" in c.short() and c.rel < 1 for c in c1)
    c2 = frontier(ctx, R, radius=0, level=2)
    forms = [c for c in c2 if c.family == "form"]
    assert {a.params["mode"] for c in forms for a in c.adds} == {"true", "false", "call"}
    assert all(a.repo_specific for c in forms for a in c.adds)
    c3 = frontier(ctx, R, radius=0, level=3)
    assert any(c.family == "touch" for c in c3)


# ------------------------------------------------------------------ form registry (Y1, Y2)
def test_registry_admits_builtin_forms_and_rejects_invalid_ones():
    reg = FormRegistry()
    assert not reg.rejected and {"validator_call", "global_config", "field_write", "field_of"} <= set(reg.forms)
    good = {"slot": "bar", "level": 2, "order": "none", "params": {"api": "string"},
            "def": ["operandOf", ["callTo", "$api"]], "ground": {"table": "calls", "side": "old", "bind": {"api": 0}}}
    assert reg.admit("x", good, [get_adapter("java")]) == []
    bad_neg = {**good, "def": ["not", ["operandOf", ["callTo", "$api"]]]}
    assert any("monotone" in e for e in reg.admit("x", bad_neg))
    bad_ground = {**good, "ground": {"table": "calls", "bind": {}}}
    assert any("not grounded" in e for e in reg.admit("x", bad_ground))
    bad_prim = {**good, "def": ["evalAnything", "$api"]}
    assert any("unknown primitive" in e for e in reg.admit("x", bad_prim))
    bad_type = {**good, "def": ["callTo", "$api"]}
    assert any("node set" in e for e in reg.admit("x", bad_type))


def test_registry_renders_and_grounds_forms():
    reg = FormRegistry()
    a = Atom("bar", "validator_call", {"callable": "m.check", "mode": "call"})
    assert reg.render(a) == 'exists(QsCall qc1 | qsCalleeName(qc1) = "m.check" and qsGuardedByCall(qc1, "call", n))'
    g = Atom("bar", "global_config", {"api": "js2py.disable_pyimport", "lib": "js2py"})
    ql = reg.render(g)
    assert 'qsCalleeName(qc1).matches("js2py" + ".%")' in ql and "qsCallAtModuleLevel(qc2)" in ql
    inst = reg.instances("global_config", {"new": {"module_calls": [["js2py.disable_pyimport", "a.py", 3]]}}, "test")
    assert [x.params for x in inst] == [{"api": "js2py.disable_pyimport", "lib": "js2py"}]
    assert get_adapter("python").atom_body(a) == reg.render(a)


# ------------------------------------------------------------------ scheduler (Y8, Y10)
def test_scheduler_exclusive_T_knapsack_and_credit():
    ctx = make_ctx()
    sched = Scheduler(ctx)
    R = [Residual("R2", "R2", size=3)]
    atoms = [Candidate("atom", 1, [Atom("snk", "api_arg", {"api": f"x.f{i}", "arg": 0})], ["R2"], by="frontier", rel=1.0)
             for i in range(3)]
    T = Candidate("T", 1, ["T1"], ["R2"], by="frontier", rel=0.8)
    batch = sched.choose(atoms + [T], R, share=4, mode="EXPLORE")
    assert batch and all(c.family == "atom" for c in batch) and len(batch) == 3  # atoms share one evaluation
    only_T = sched.choose([T], R, share=4, mode="EXPLORE")
    assert only_T == [T]
    applied = [{"family": "atom", "short": atoms[0].short(), "targets": ["R2"], "atom_ids": [atoms[0].adds[0].id]}]
    out = sched.credit(applied, {"R2": 3}, [Residual("R2", "R2", size=1)])
    assert out[0]["reward"] == 1.0 and ctx.stats.rate("atom", "R2") == 1.0
    # UCB: an untried family scores higher than a tried one with the same rel and cost
    for _ in range(5):
        ctx.stats.add("class", "R2", 0)
    a = Candidate("class", 1, ["xss"], ["R2"], rel=0.5, cost=2)
    b = Candidate("source", 1, ["file"], ["R2"], rel=0.5, cost=2)
    assert sched.score(b, R) > sched.score(a, R)


def test_stats_roundtrip():
    s = Stats()
    s.add("atom", "R3", 1)
    s.add("atom", "R3", 0)
    assert Stats(json.loads(json.dumps(s.to_dict()))).rate("atom", "R3") == 0.5


# ------------------------------------------------------------------ proposer (Y12): structured, grounded, retried
def test_proposer_validates_targets_and_levels_with_feedback(monkeypatch, tmp_path):
    from qlscout.agents import llm
    from qlscout.agents.policy import DefaultPolicy
    from qlscout.agents.roles import LLMPolicy

    facts = {"old": {"callables": [["java.io.File.<init>", "external", 2, 4]], "calls": []}, "new": {}}
    ctx = make_ctx(facts, lang="java")
    R = [Residual("R2", "R2")]
    ctx.residuals = R
    bad = {"diagnosis": "d", "proposals": [
        {"targets": ["R9"], "family": "atom", "atoms": [], "classes": [], "sources": [], "form_name": None, "form": None, "why": ""},
        {"targets": ["R2"], "family": "touch", "atoms": [], "classes": [], "sources": [], "form_name": None, "form": None, "why": ""}]}
    good = {"diagnosis": "d", "proposals": [
        {"targets": ["R2"], "family": "atom", "classes": [], "sources": [], "form_name": None, "form": None, "why": "w",
         "atoms": [{"call_id": None, "callable_id": "java.io.File.<init>", "side": "old", "role": "sink", "arg": 0, "kind": "", "why": ""}]}]}
    replies = [[("submit_answer", bad)], [("submit_answer", good)]]
    sent = []

    def post(cfg, payload):
        sent.append(payload)
        calls = [{"id": f"c{len(sent)}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for n, a in replies.pop(0)]
        return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": calls}}]}

    monkeypatch.setattr(llm, "_post", post)
    pol = LLMPolicy(llm.LLMConfig("u", "m", "k"), str(tmp_path), DefaultPolicy())
    cands = pol.propose(ctx, R, [], "EXPLORE")
    assert [c.short() for c in cands] == ["atom:api_arg:java.io.File.<init>#0"]
    fed = [m for m in sent[1]["messages"] if m["role"] == "tool"][-1]["content"]
    assert "open residuals" in fed and "level 3 is not open" in fed


def test_rollback_retires_atoms_of_a_timed_out_expansion():
    from types import SimpleNamespace

    from qlscout.scheduler import Stats
    from qlscout.search import rollback

    a = SimpleNamespace()
    ctx = SimpleNamespace(space=SimpleNamespace(atoms={"x": a}), stats=Stats(), chi="arg", cap_T=lambda: True)
    out = rollback(ctx, [{"family": "atom", "short": "atom:x", "targets": ["R2"], "atom_ids": ["x"]},
                         {"family": "touch", "short": "touch:arg", "targets": ["R3:a|b"], "atom_ids": []}])
    assert out == ["atom:x", "touch:arg"]
    assert a._dead and ctx.chi == "node"
    assert ctx.stats.rate("atom", "R2") == 0.0 and ctx.stats.rate("touch", "R3") == 0.0


def test_minimal_discriminators_are_minimal_hitting_sets():
    from qlscout.exploit import minimal_discriminators
    from qlscout.model import Atom

    a = Atom("bar", "check", {"mode": "cond", "ops": ["File", "getCanonicalPath", "replace", "startsWith"],
                              "consts": [], "branch": True})
    one = [{"mode": "cond", "ops_by_var": {"p": ["replace", "startsWith"]}, "consts": []}]
    got = sorted(tuple(x.params["ops"]) for x in minimal_discriminators(a, one, 12))
    assert got == [("File",), ("getCanonicalPath",)]  # one old site: singletons of what the fix added
    two = one + [{"mode": "cond", "ops_by_var": {"q": ["File", "startsWith"]}, "consts": []}]
    got = sorted(tuple(x.params["ops"]) for x in minimal_discriminators(a, two, 12))
    assert got == [("File", "replace"), ("getCanonicalPath",)]  # minimal hitting sets of {File,gCP}, {gCP,replace}
    same = [{"mode": "cond", "ops_by_var": {"p": a.params["ops"]}, "consts": []}]
    assert minimal_discriminators(a, same, 12) == []  # the old check already applies every operation
    assert len(minimal_discriminators(a, [], 12)) == 4  # no old check: every single operation
