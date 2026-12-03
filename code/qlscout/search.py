from __future__ import annotations

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Optional

from . import analysis, config, exploit, facts as factsmod, generators, space as spacemod
from .budget import BudgetExceeded, BudgetLedger, IterationBudget
from .codeql import CodeQL, QueryTimeout
from .evidence import NONE, EvidenceRunner, ends
from .exploit import ExploitResult, judge, objective  # noqa: F401 - re-exported for callers and tests
from .lang import get as get_adapter
from .lang.forms import FormRegistry
from .model import Atom, Candidate, Case, Space
from .params import SearchParams
from .prepare import load_deltas
from .scheduler import Scheduler, Stats


# ------------------------------------------------------------------ search state
@dataclass
class Ctx:
    case: Case
    ad: object
    cq: CodeQL
    runner: EvidenceRunner
    space: Space
    facts: dict
    p: SearchParams
    ledger: BudgetLedger
    log: list = field(default_factory=list)
    classes: list = field(default_factory=list)
    sources_added: list = field(default_factory=list)
    library_mode: bool = False
    T: str = "T0"
    chi: str = "node"  # touch relation (coordinate of the hypothesis)
    policy: object = None
    refined: set = field(default_factory=set)
    last_barrier_fails: dict = field(default_factory=dict)
    t_cap: Optional[str] = None  # highest level still affordable after a query timeout
    verified: dict = field(default_factory=dict)  # candidate key -> real-run verdict
    incumbent: Optional[dict] = None
    forms: object = None  # FormRegistry
    radius: int = 0  # frontier radius around dV
    level: int = 1  # open level of the hypothesis language (1 instances, 2 forms, 3 structure)
    stats: Stats = field(default_factory=Stats)
    stagnation: int = 0  # consecutive iterations whose batch earned no credit
    pending: Optional[dict] = None  # batch applied last iteration, credited after the next exploitation
    history: list = field(default_factory=list)  # per iteration: mode, batch, credit (fed to the agent)
    residuals: list = field(default_factory=list)
    frontier_cache: list = field(default_factory=list)
    costly: list = field(default_factory=list)  # [s, k] pairs whose barrier queries timed out (not retried)
    exhausted: bool = False  # set when no admissible candidate is left at any open level
    agent_calls: int = 0  # Proposer sessions so far (capped by p.proposer_max_calls)

    # ------------------------------------------------------------ levels
    def levels(self) -> list:
        lv = self.p.t_levels
        return lv[: lv.index(self.t_cap) + 1] if self.t_cap in lv else list(lv)

    def next_T(self) -> Optional[str]:
        lv = self.levels()
        i = lv.index(self.T) if self.T in lv else -1
        return lv[i + 1] if i + 1 < len(lv) else None

    def cap_T(self) -> bool:
        lv = self.p.t_levels
        i = lv.index(self.T) if self.T in lv else 0
        if i == 0:
            return False
        self.t_cap = self.T = lv[i - 1]
        return True

    @property
    def fp_budget(self) -> int:
        return self.p.fp_budget

    @property
    def budget(self) -> int:
        return self.ledger.limit

    def note(self, kind: str, **kw) -> None:
        self.log.append({"t": round(time.time(), 1), "kind": kind, **kw})

    def check_budget(self, verifying: bool = False) -> None:
        self.ledger.check(verifying)

    def evaluate(self, side: str, srcs, snks, bars, with_none=True, tag="") -> None:
        self.check_budget()
        self.runner.evaluate(side, self.T, srcs, snks, bars, with_none=with_none, tag=tag)

    def evaluate_both(self, srcs, snks, bars, with_none=True, tag="") -> None:
        self.check_budget()
        self.runner.evaluate_both(self.T, srcs, snks, bars, with_none=with_none, tag=tag)

    def srcs(self):
        return [a for a in self.space.slot("src") if not getattr(a, "_dead", False)]

    def snks(self):
        return [a for a in self.space.slot("snk") if not getattr(a, "_dead", False)]

    def describe(self, g: dict) -> dict:
        return exploit.describe(self, g)


def summarize_tensor(ctx: Ctx) -> dict:
    """Compact, structured evidence summary for agents and for the result file."""
    t = ctx.runner.tensor
    out = {"T": ctx.T, "chi": ctx.chi, "pairs": []}
    for s in ctx.srcs():
        for k in ctx.snks():
            po = t.paths("old", ctx.T, NONE, [s.id], [k.id], ctx.chi)
            pn = t.paths("new", ctx.T, NONE, [s.id], [k.id], ctx.chi)
            if po or pn:
                out["pairs"].append({"source": s.short(), "sink": k.short(), "alerts_old": len(ends(po)),
                                     "touch_old": len(ends(po, True)), "alerts_new": len(ends(pn)), "touch_new": len(ends(pn, True))})
    return out


# ------------------------------------------------------------------ phases
def phase_atoms(ctx: Ctx, policy) -> None:
    plan = policy.analyse(ctx)
    ctx.classes = plan["classes"]
    ctx.library_mode = plan.get("library_mode", False)
    ctx.note("analyse", **plan)
    sch = spacemod.schemas()
    ctx.sources_added = sorted({s for c in ctx.classes for s in sch.get(c, {}).get("sources", [])} | set(plan.get("sources", [])))
    srcs, snks = spacemod.class_atoms(ctx.ad, ctx.classes, ctx.library_mode)
    srcs += spacemod.source_atoms(ctx.ad, plan.get("sources", []), False, "analyst")
    snks += spacemod.sink_atoms(ctx.ad, plan.get("sink_kinds", []), "analyst")
    for a in srcs + snks:
        ctx.space.add(a)
    for a in policy.model_calls(ctx):
        ctx.space.add(a)


def prune_empty(ctx: Ctx) -> None:
    """Drop atoms that denote no node on either database (they cannot change any constraint)."""
    srcs, snks = ctx.srcs(), ctx.snks()
    counts = {}
    for side in ("old", "new"):
        ctx.check_budget()
        for aid, c in ctx.runner.stats(side, srcs, snks).items():
            counts[aid] = counts.get(aid, 0) + c
    dead = [a for a in srcs + snks if counts.get(a.id, 0) == 0]
    for a in dead:
        a._dead = True
    ctx.note("prune", empty=[a.short() for a in dead])


def apply(ctx: Ctx, batch: list[Candidate]) -> list[dict]:
    """Grow the space with a batch (monotone: atoms, forms and levels are only added, C4)."""
    out = []
    for c in batch:
        ids: list = []
        if c.family == "class":
            new = [x for x in c.adds if x not in ctx.classes]
            srcs, snks = spacemod.class_atoms(ctx.ad, new, ctx.library_mode)
            ids = [a.id for a in srcs + snks if ctx.space.add(a)]
            ctx.classes += new
            sch = spacemod.schemas()
            ctx.sources_added = sorted(set(ctx.sources_added) | {s for x in new for s in sch.get(x, {}).get("sources", [])})
        elif c.family == "source":
            ids = [a.id for a in spacemod.source_atoms(ctx.ad, c.adds, False, f"{c.by}:source") if ctx.space.add(a)]
            ctx.sources_added = sorted(set(ctx.sources_added) | set(c.adds))
        elif c.family == "library_mode":
            ctx.library_mode = True
            a = Atom("src", "param_public", {}, origin=f"{c.by}:library")
            ids = [a.id] if ctx.space.add(a) else []
        elif c.family in ("atom", "form"):
            ids = [a.id for a in c.adds if isinstance(a, Atom) and ctx.space.add(a)]
        elif c.family == "T":
            ctx.T = c.adds[0]
        elif c.family == "touch":
            ctx.chi = c.adds[0]
        out.append({"family": c.family, "short": c.short(), "targets": c.targets, "by": c.by, "atom_ids": ids,
                    "rel": c.rel, "cost": c.cost, "why": c.why[:200]})
    ctx.note("expand", batch=[{k: v for k, v in x.items() if k != "atom_ids"} for x in out])
    return out


def rollback(ctx: Ctx, applied: list[dict]) -> list[str]:
    """Undo an expansion whose evaluation timed out: its atoms are retired (kept in the space, so they are not
    proposed again), a T step is capped, a touch step reverted; each candidate gets reward 0."""
    out = []
    for x in applied:
        for aid in x.get("atom_ids", []):
            if aid in ctx.space.atoms:
                ctx.space.atoms[aid]._dead = True
        if x["family"] == "T":
            ctx.cap_T()
        elif x["family"] == "touch":
            ctx.chi = "node"
        for k in {t.split(":")[0] for t in x["targets"]} or {"none"}:
            ctx.stats.add(x["family"], k, 0.0)
        out.append(x["short"])
    return out


def _count(xs) -> dict:
    out: dict = {}
    for x in xs:
        out[str(x)] = out.get(str(x), 0) + 1
    return out


# ------------------------------------------------------------------ driver
STATE_FILES = ("evidence.jsonl", "space.json", "state.json", "agents.jsonl")


def run_case(case: Case, cq: CodeQL, params: SearchParams | None = None, policy=None) -> dict:
    """Run (or resume) the search for one case. All limits come from `params`."""
    from .agents.policy import make_policy

    p = params or SearchParams.load()
    meta = json.load(open(os.path.join(config.case_dir(case.cve), "prepared.json")))
    cdir = config.run_dir(case.cve)
    ad = get_adapter(case.lang)
    deltas = load_deltas(case.cve)
    dbs = {"old": meta["db_old"], "new": meta["db_new"]}
    if p.db_clone:  # private databases for this run (parallel runs of the same case); results are shared
        from .codeql import clone_db

        dbs = {side: clone_db(db, p.db_clone) for side, db in dbs.items()}
    t0, runs0 = time.time(), cq.runs
    if not p.resume:
        for f in STATE_FILES:
            if os.path.exists(os.path.join(cdir, f)):
                os.remove(os.path.join(cdir, f))
    space = Space()
    state = {}
    if p.resume and os.path.isfile(os.path.join(cdir, "space.json")):
        space = Space.from_json(json.load(open(os.path.join(cdir, "space.json"))))
        state = json.load(open(os.path.join(cdir, "state.json"))) if os.path.isfile(os.path.join(cdir, "state.json")) else {}
    runner = EvidenceRunner(case.cve, ad, cq, deltas, dbs, space.atoms, batch=p.barrier_batch)
    ledger = BudgetLedger(cq, p.budget, p.verify_reserve, p.iter_min_budget)
    ctx = Ctx(case, ad, cq, runner, space, {}, p, ledger, forms=FormRegistry())
    ad.registry = ctx.forms
    _restore(ctx, state)
    cq.timeout = p.query_timeout
    policy = policy or make_policy(p.llm and p.llm_roles != "none", cdir, p.agent_steps, p.llm_roles)
    if state.get("policy"):
        policy.restore(state["policy"])
    ctx.policy = policy
    sched = Scheduler(ctx)
    result: dict = {"cve": case.cve, "lang": case.lang, "params": p.to_dict(), "resumed": bool(state)}
    last_why = ""
    try:
        if not deltas:
            return _finish(ctx, result, "flagged", "diff has no non-test source change", t0, runs0)
        ctx.check_budget()
        cq.timeout = max(p.facts_timeout, p.query_timeout)  # facts run once per database and are cached
        with ThreadPoolExecutor(max_workers=2) as ex:
            futs = {side: ex.submit(factsmod.run_facts, case.cve, side, dbs[side], deltas, ad, cq) for side in ("old", "new")}
            for side, f in futs.items():
                ctx.facts[side] = f.result()
        cq.timeout = p.query_timeout
        # the wall clock counts everything after the one-time facts: atom phase, pruning and every query of an
        # iteration (checking it only between iterations let one iteration of 20-min queries overrun the unit cap)
        t_search = time.time()
        cq.deadline = t_search + p.wall_clock_s
        # facts are one-time preparation (cached): they do not count against the search budget
        result["fact_runs"] = cq.runs - runs0
        result["facts_partial"] = factsmod.partial(case.cve)
        ledger.limit = p.budget + cq.runs
        runner.names = factsmod.delta_names(case.cve)
        if not runner.names:
            return _finish(ctx, result, "flagged", "no changed callable found in either database", t0, runs0)
        if state:
            ctx.note("resume", atoms=len(space.atoms), T=ctx.T, classes=ctx.classes, level=ctx.level, radius=ctx.radius)
        else:
            phase_atoms(ctx, policy)
            if p.prune_empty:
                prune_empty(ctx)
        improve_left = p.improve_rounds
        start = int(state.get("it", 0))
        for it in range(start, p.iterations):
            if time.time() - t_search > p.wall_clock_s:
                ctx.note("stop", why="wall-clock limit", seconds=round(time.time() - t_search))
                last_why = f"cost: wall-clock limit of {p.wall_clock_s // 60} min reached"
                break
            share = ledger.begin_iteration(p.iterations - it)
            runs_it = cq.runs
            xr = ExploitResult()
            # ---- exploit
            try:
                xr = exploit.run(ctx, result, it)
            except IterationBudget as e:
                xr.budget_hit = True
                ctx.note("budget", where=f"iteration {it}", msg=str(e))
            except QueryTimeout as e:
                # A timeout is the cost of the last expansion, not the end of the case: undo it and go on.
                T = ctx.T
                if ctx.pending:
                    undone = rollback(ctx, ctx.pending["batch"])
                    ctx.pending = None
                    ctx.note("timeout", where="pairs", T=T, rolled_back=undone, error=str(e)[:300])
                    last_why = f"query timeout after expanding {', '.join(undone)[:200]}"
                    _save_state(ctx, it + 1)
                    continue
                if not ctx.cap_T():
                    raise
                ctx.note("timeout", T=T, fallback=ctx.T, error=str(e)[:300])
                last_why = f"query timeout at {T}"
                continue
            finally:
                ledger.end_iteration()
            last_why = xr.why or last_why
            # ---- analyze
            R = analysis.residuals(ctx, xr)
            ctx.residuals = R
            credit = []
            if ctx.pending:
                credit = sched.credit(ctx.pending["batch"], ctx.pending["before"], R)
                ctx.stagnation = 0 if any(c["reward"] for c in credit) else ctx.stagnation + 1
                ctx.pending = None
            ctx.note("iteration", it=it, runs=cq.runs - runs_it, share=share, T=ctx.T, chi=ctx.chi, level=ctx.level,
                     radius=ctx.radius, residuals=[r.id for r in R], credit=credit,
                     incumbent=ctx.describe(ctx.incumbent)["text"] if ctx.incumbent else None)
            if ctx.history:
                ctx.history[-1]["credit"] = credit
            if not R:
                break
            if ctx.incumbent is not None:
                if improve_left <= 0:
                    break
                improve_left -= 1
            # ---- propose, prune, choose (escalate radius / level when nothing is left)
            mode = sched.mode(R)
            batch = []
            calls_at_start = ctx.agent_calls
            while True:
                # the agent is asked at most once per iteration, not again at every radius/level escalation
                cands, front = generators.propose(ctx, R, mode, policy, allow_agent=ctx.agent_calls == calls_at_start)
                ctx.frontier_cache = front
                cands, pruned = analysis.hard_prune(ctx, cands, R)
                if p.scheduler != "random":  # B7 ignores relevance
                    cands = [c for c in cands if c.rel > 0]
                stuck = ctx.stagnation >= p.stagnation_k and mode != "INTENSIFY"
                if cands and not (stuck and analysis.certificate(ctx, R, ctx.level) and ctx.level < p.level_max):
                    batch = sched.choose(cands, R, share, mode)
                    ctx.note("choose", mode=mode, candidates=len(cands), pruned=pruned[:20], n_pruned=len(pruned),
                             by_candidates=_count(c.by for c in cands), by_chosen=_count(c.by for c in batch),
                             pruned_why=_count(w.split(":")[0][:80] for _, w in pruned),
                             batch=[f"{c.short()} rel={c.rel:.2f} cost={c.cost:.1f} score={sched.score(c, R):.2f}" for c in batch])
                    break
                if mode == "INTENSIFY":
                    break
                if ctx.radius < p.radius_max:
                    ctx.radius += 1
                    ctx.note("escalate", radius=ctx.radius, level=ctx.level)
                    continue
                if ctx.level < p.level_max and analysis.certificate(ctx, R, ctx.level):
                    ctx.level += 1
                    ctx.radius = 0
                    ctx.stagnation = 0
                    ctx.note("escalate", radius=ctx.radius, level=ctx.level, certificate=[r.id for r in R])
                    continue
                break
            if not batch:
                ctx.note("stop", why="no admissible candidate at any open level", residuals=[r.id for r in R])
                ctx.exhausted = True
                break
            applied = apply(ctx, batch)
            ctx.pending = {"batch": applied, "before": {r.id: r.size for r in R}}
            ctx.history.append({"it": it, "mode": mode, "residuals": [r.id for r in R],
                                "batch": [x["short"] for x in applied]})
            _save_state(ctx, it + 1)
        return _conclude(ctx, result, last_why, t0, runs0)
    except BudgetExceeded as e:
        return _conclude(ctx, result, f"budget: {e}", t0, runs0)
    except QueryTimeout as e:
        return _conclude(ctx, result, f"cost: {e}", t0, runs0)
    finally:
        cq.deadline = None


def _grace(ctx: Ctx) -> None:
    """Final queries of the incumbent (issues, write_final) get 10 more minutes past the wall clock."""
    if ctx.cq.deadline is not None:
        ctx.cq.deadline = max(ctx.cq.deadline, time.time() + 600)


def _conclude(ctx: Ctx, result: dict, why: str, t0: float, runs0: int) -> dict:
    _grace(ctx)
    g = ctx.incumbent
    result["residuals_open"] = [r.to_dict() for r in ctx.residuals]
    result["levels"] = {"level": ctx.level, "radius": ctx.radius, "T": ctx.T, "chi": ctx.chi}
    result["stats"] = ctx.stats.to_dict()
    result["budget_spent"] = ctx.ledger.spent
    if g is None:
        kinds = sorted({r.kind for r in ctx.residuals})
        state = "exhausted" if ctx.exhausted else "stopped"
        return _finish(ctx, result, "refused", why + (f" [open: {', '.join(kinds)}; level {ctx.level} {state}]" if kinds else ""),
                       t0, runs0)
    mech = "removal" if g["b"] is None else "guard"
    result["issues"] = exploit.issues(ctx, g)
    exploit.write_final(ctx, g)  # query/ holds the accepted solution, not the last verified candidate
    return _finish(ctx, result, "accepted", f"{mech}; " + ctx.describe(g)["text"], t0, runs0)


def _state(ctx: Ctx, it: int) -> dict:
    return {"T": ctx.T, "t_cap": ctx.t_cap, "chi": ctx.chi, "classes": ctx.classes, "sources_added": ctx.sources_added,
            "library_mode": ctx.library_mode, "level": ctx.level, "radius": ctx.radius, "it": it,
            "stagnation": ctx.stagnation, "stats": ctx.stats.to_dict(), "history": ctx.history[-20:],
            "ledger": ctx.ledger.state(), "verified": ctx.verified, "refined": sorted(ctx.refined),
            "incumbent": ctx.incumbent, "costly": ctx.costly, "agent_calls": ctx.agent_calls, "dead": [a.id for a in ctx.space.atoms.values() if getattr(a, "_dead", False)],
            "policy": ctx.policy.state() if ctx.policy is not None else None}


def _restore(ctx: Ctx, st: dict) -> None:
    if not st:
        ctx.T = ctx.p.t_levels[0]
        return
    ctx.T = st.get("T", ctx.p.t_levels[0])
    ctx.t_cap = st.get("t_cap")
    ctx.chi = st.get("chi", "node")
    ctx.classes = st.get("classes", [])
    ctx.sources_added = st.get("sources_added", [])
    ctx.library_mode = st.get("library_mode", False)
    ctx.level = st.get("level", 1)
    ctx.radius = st.get("radius", 0)
    ctx.stagnation = st.get("stagnation", 0)
    ctx.costly = [list(x) for x in st.get("costly", [])]
    ctx.agent_calls = int(st.get("agent_calls", 0))
    ctx.stats = Stats(st.get("stats"))
    ctx.history = list(st.get("history", []))
    ctx.ledger.restore(st.get("ledger"))
    ctx.verified = dict(st.get("verified", {}))
    ctx.refined = set(st.get("refined", []))
    inc = st.get("incumbent")
    if inc and all(i in ctx.space.atoms for i in inc["S"] + inc["K"]) and (not inc["b"] or inc["b"] in ctx.space.atoms):
        ctx.incumbent = inc
    for aid in st.get("dead", []):
        if aid in ctx.space.atoms:
            ctx.space.atoms[aid]._dead = True


def _save_state(ctx: Ctx, it: int) -> None:
    cdir = config.run_dir(ctx.case.cve)
    json.dump(_state(ctx, it), open(os.path.join(cdir, "state.json"), "w"), indent=1, default=str)
    spacemod.save(ctx.space, ctx.case.cve)


def _finish(ctx: Ctx, result: dict, status: str, summary: str, t0: float, runs0: int) -> dict:
    cdir = config.run_dir(ctx.case.cve)
    st = _state(ctx, 0)  # a finished run restarts its iterations on resume (with all evidence kept)
    json.dump(st, open(os.path.join(cdir, "state.json"), "w"), indent=1, default=str)
    result.update({"status": status, "summary": summary, "codeql_runs": ctx.cq.runs - runs0,
                   "seconds": round(time.time() - t0, 1), "classes": ctx.classes, "T": ctx.T,
                   "evidence": summarize_tensor(ctx) if ctx.space.atoms else {}})
    spacemod.save(ctx.space, ctx.case.cve)
    json.dump(result, open(os.path.join(cdir, "result.json"), "w"), indent=2, default=str)
    json.dump(ctx.log, open(os.path.join(cdir, "log.json"), "w"), indent=1, default=str)
    return result
