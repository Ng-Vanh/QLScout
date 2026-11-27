from __future__ import annotations

from . import facts as factsmod
from .evidence import NONE, ends
from .exploit import ExploitResult, issues
from .model import Atom, Candidate, Residual

MAX_R3 = 6  # residuals kept per kind (largest first), to bound what agents and the scheduler see


def _short(ctx, aid: str) -> str:
    return ctx.space.atoms[aid].short()


def delta_units(ctx, side: str = "old") -> list[str]:
    return sorted({r[0] for r in ctx.facts.get(side, {}).get("delta", [])})


# ------------------------------------------------------------------ residuals
def residuals(ctx, xr: ExploitResult) -> list[Residual]:
    t = ctx.runner.tensor
    out: list[Residual] = []
    if ctx.incumbent is not None:
        iss = issues(ctx, ctx.incumbent)
        if iss:
            out.append(Residual("Rq", "Rq", {"issues": iss, "incumbent": ctx.describe(ctx.incumbent)["text"]}, len(iss)))
        return out  # with an incumbent only its quality matters

    S, K = [a.id for a in ctx.srcs()], [a.id for a in ctx.snks()]
    if not xr.viable:
        units = delta_units(ctx)
        touched = t.touched("old", ctx.T, NONE, S, K)
        untouched = [u for u in units if u not in touched]
        out.append(Residual("R2", "R2", {"untouched": untouched[:30], "changed": len(units), "chi": ctx.chi,
                                         "T": ctx.T}, max(len(untouched), 1)))
        stray = []
        for (s, k), ps in t.cells.get(("old", ctx.T, NONE), {}).items():
            if ps and not any(p[3 if ctx.chi == "arg" else 2] for p in ps):
                stray.append({"pair": [_short(ctx, s), _short(ctx, k)], "flows": len(ps),
                              "sinks": sorted({p[1] for p in ps})[:3]})
        if stray:
            stray.sort(key=lambda x: -x["flows"])
            out.append(Residual("R2f", "R2f", {"pairs": stray[:MAX_R3]}, len(stray)))
        return out

    r3 = []
    for s, k in xr.guard:
        fails = xr.barrier_fail.get((s, k), {})
        ok = any(sol["S"] == [s] and sol["K"] == [k] for sol in xr.sols)
        if ok:
            continue
        surv = sorted({f"{a} -> {b}" for a, b, tch in t.paths("new", ctx.T, NONE, [s], [k], ctx.chi) if tch})
        by = {}
        for h in fails.values():
            by[h] = by.get(h, 0) + 1
        r3.append(Residual(f"R3:{_short(ctx, s)}|{_short(ctx, k)}", "R3",
                           {"pair": [_short(ctx, s), _short(ctx, k)], "ids": [s, k], "surviving_new": surv[:5],
                            "barriers_tried": len(fails), "failed_by": by,
                            "too_costly": (s, k) in set(xr.costly)}, max(len(surv), 1)))
    r3.sort(key=lambda r: -r.size)
    out += r3[:MAX_R3]
    h5 = sum(1 for f in xr.barrier_fail.values() for h in f.values() if h == "H5")
    if h5 and not xr.sols:
        out.append(Residual("R5", "R5", {"barrier_pair_failures": h5}, h5))
    s1 = []
    for s, k in xr.removal:
        v = None
        try:
            from .exploit import judge

            v = judge(t, ctx.T, [s], [k], None, ctx.fp_budget, ctx.chi)
        except Exception:  # noqa: BLE001
            pass
        if v and not v["S1"]:
            s1.append([_short(ctx, s), _short(ctx, k), v["alerts_old"]])
    if s1:
        out.append(Residual("RS1", "RS1", {"pairs": s1[:MAX_R3]}, len(s1)))
    if xr.sols and ctx.incumbent is None and xr.why.startswith("no candidate survived"):
        out.append(Residual("RV", "RV", {"why": xr.why}, 1))
    return out


# ------------------------------------------------------------------ frontier
REL = {0: 1.0, 1: 0.5, 2: 0.25}


def _cand(family, level, adds, targets, radius, why, by="frontier") -> Candidate:
    return Candidate(family, level, adds, targets, by=by, rel=REL.get(radius, 0.1), radius=radius, why=why)


def frontier(ctx, R: list[Residual], radius: int, level: int) -> list[Candidate]:
    """Candidates adjacent to the changed region, for the open residuals, up to `radius` and `level`."""
    old, new = ctx.facts.get("old", {}), ctx.facts.get("new", {})
    out: list[Candidate] = []
    kinds = {r.kind for r in R}
    ids = {k: [r.id for r in R if r.kind == k] for k in kinds}
    cap = ctx.p.frontier_per_residual

    def sinks_in_delta(targets):
        seen = set()
        for c in factsmod.external_calls(old.get("calls", [])):
            for i in c["args"][:3]:
                a = Atom("snk", "api_arg", {"api": c["api"], "arg": int(i)}, origin="frontier:0")
                if not c["api"].startswith("?.") and a.id not in seen:
                    seen.add(a.id)
                    out.append(_cand("atom", 1, [a], targets, 0, f"external call in the changed code ({c['sites'][0]})"))
        if radius >= 1:
            for caller, api, origin, nargs, d in old.get("callgraph", []):
                if origin != "external" or int(d) != 1 or api.startswith("?."):
                    continue
                for i in range(min(int(nargs), 2)):
                    a = Atom("snk", "api_arg", {"api": api, "arg": i}, origin="frontier:1")
                    if a.id not in seen:
                        seen.add(a.id)
                        out.append(_cand("atom", 1, [a], targets, 1, f"external call next to the changed code (in {caller})"))

    def sources_near_delta(targets):
        for name, i, pname in old.get("delta_params", []):
            a = Atom("src", "param_of", {"callable": name, "arg": int(i)}, origin="frontier:0", repo_specific=True)
            out.append(_cand("atom", 1, [a], targets, 0, f"parameter {pname} of a changed callable"))
        for c in factsmod.external_calls(old.get("calls", [])):
            if not c["api"].startswith("?."):
                a = Atom("src", "api_return", {"api": c["api"], "arg": "ret"}, origin="frontier:0")
                out.append(_cand("atom", 1, [a], targets, 0, "value returned by an external call in the changed code"))

    def validator_checks(targets):
        """Level 2: the built-in check form grounded at calls of changed callables (the fix changed a validator's
        body, not the call): ops are those the NEW body applies, so on the vulnerable version the atom matches
        nothing and H5 holds."""
        from . import space as spacemod

        sites = factsmod.check_sites(new.get("delta_checks", []))
        for a in spacemod.barrier_atoms(sites, (), ctx.p.max_ops, ctx.p.max_consts)[:cap]:
            a.origin = "grammar:check@delta-call"
            out.append(_cand("form", 2, [a], targets, 0, f"check applied by a changed validator ({a.note})", by="grammar"))

    def forms_for(kind, targets):
        reg = ctx.forms
        for name in reg.for_residual(kind, level):
            if reg.forms[name]["level"] > level:
                continue
            inst = reg.instances(name, ctx.facts, origin=f"grammar:{name}")
            for a in inst[:cap]:
                out.append(_cand("form", reg.forms[name]["level"], [a], targets, 0, f"form {name}: {reg.forms[name].get('doc', '')[:90]}",
                                 by="grammar"))

    if "R2" in kinds:
        sinks_in_delta(ids["R2"])
        sources_near_delta(ids["R2"])
        if level >= 2:
            forms_for("R2", ids["R2"])
            validator_checks(ids["R2"])
        if level >= 3 and ctx.chi == "node":
            out.append(Candidate("touch", 3, ["arg"], ids["R2"], by="frontier", rel=0.5,
                                 why="flows may reach the changed code only through a call of it (validator)"))
    if "R2f" in kinds:
        sources_near_delta(ids["R2f"])
        if level >= 2:
            forms_for("R2f", ids["R2f"])
        nxt = ctx.next_T()
        if nxt and level >= 1:  # raising T is the standard answer to stray flows (Proposition 10 allows it)
            out.append(Candidate("T", 3 if level >= 3 else 1, [nxt], ids["R2f"], by="frontier", rel=0.8,
                                 why="flows exist but miss the changed code: fields or unmodeled library calls"))
    if "R3" in kinds:
        sinks_in_delta(ids["R3"])
        if getattr(ctx.p, "frontier_r3_sources", True):
            # flows survive every barrier: the source may be wrong. The value the fix checks is often a parameter
            # of the changed callable (a sanitizer such as filterContent(value)), so offer those sources too.
            sources_near_delta(ids["R3"])
        if not ctx.library_mode:
            out.append(Candidate("library_mode", 1, ["param_public"], ids["R3"], by="frontier", rel=0.4,
                                 why="the fix may validate a public API parameter rather than the assumed source"))
        if level >= 2:
            forms_for("R3", ids["R3"])
            validator_checks(ids["R3"])
    if "RV" in kinds:
        nxt = ctx.next_T()
        if nxt:
            out.append(Candidate("T", 1, [nxt], ids["RV"], by="frontier", rel=0.5,
                                 why="the tensor prediction did not survive the real run"))
    if "Rq" in kinds and ctx.incumbent is not None:
        out += _incumbent_frontier(ctx, ids["Rq"])
    # novelty: drop candidates whose atoms are all known
    res, seen = [], set()
    for c in out:
        if c.family in ("atom", "form") and all(a.id in ctx.space.atoms for a in c.adds):
            continue
        if c.key() in seen:
            continue
        seen.add(c.key())
        res.append(c)
    return res


def _incumbent_frontier(ctx, targets) -> list[Candidate]:
    """Neighbours of h°: the public callees of its repo-specific sinks, patch barriers for a removal."""
    out = []
    g = ctx.incumbent
    a = ctx.space.atoms
    graph = ctx.facts.get("old", {}).get("callgraph", [])
    for aid in g["K"]:
        x = a[aid]
        if x.repo_specific and x.form == "callable_arg":
            for caller, api, origin, nargs, _ in graph:
                if caller == x.params["callable"] and origin == "external" and not api.startswith("?."):
                    for i in range(min(int(nargs), 2)):
                        at = Atom("snk", "api_arg", {"api": api, "arg": i}, origin="frontier:incumbent")
                        out.append(Candidate("atom", 1, [at], targets, by="frontier", rel=0.9,
                                             why=f"public API called by the repository sink {x.short()}"))
    for aid in g["S"]:
        x = a[aid]
        if x.repo_specific and x.form in ("param_of", "callable_return"):
            out.append(Candidate("library_mode", 1, ["param_public"], targets, by="frontier", rel=0.5,
                                 why=f"a public API parameter instead of the repository source {x.short()}"))
    return out


def certificate(ctx, R: list[Residual], level: int) -> bool:
    """Level `level` is exhausted for the open residuals: no frontier candidate of that level is new."""
    return not [c for c in frontier(ctx, R, ctx.p.radius_max, level) if c.level <= level]


# ------------------------------------------------------------------ pruning and relevance
def hard_prune(ctx, cands: list[Candidate], R: list[Residual]) -> tuple[list[Candidate], list[tuple[str, str]]]:
    """Remove only candidates that provably cannot create a new feasible hypothesis.

    - T raise when no residual R2/R2f/RV is open (Proposition 10: the hypotheses it creates are >= hypotheses
      that already fail H3 or S1), or when T is already the highest level;
    - touch "arg" when it is already the touch relation; library mode when it is already on;
    - candidates that add nothing new (novelty).
    """
    kinds = {r.kind for r in R}
    kept, pruned = [], []
    for c in cands:
        why = None
        if c.family == "T":
            if not ctx.next_T():
                why = "T is already the highest level"
            elif ctx.p.use_hard_prune and not kinds & {"R2", "R2f", "RV"}:
                why = "Proposition 10: only R3/R5/RS1/Rq are open, raising T cannot create a feasible hypothesis"
        elif c.family == "touch" and ctx.chi == "arg":
            why = "touch relation is already arg"
        elif c.family == "library_mode" and ctx.library_mode:
            why = "library mode is already on"
        elif c.family in ("atom", "form") and c.adds and all(a.id in ctx.space.atoms for a in c.adds):
            why = "adds no new atom"
        elif c.family == "class" and not [x for x in c.adds if x not in ctx.classes]:
            why = "bug classes already in the space"
        elif c.family == "source" and not [x for x in c.adds if x not in ctx.sources_added]:
            why = "threat models already in the space"
        if why:
            pruned.append((c.short(), why))
        else:
            kept.append(c)
    return kept, pruned


def relevance(ctx, cands: list[Candidate], front: list[Candidate]) -> None:
    """rel(o) for candidates of rules and agents: the frontier's rel for atoms it contains, else a small floor
    (> 0, so that every candidate keeps a chance to be chosen: completeness)."""
    by_atom = {}
    for f in front:
        for a in f.adds:
            if isinstance(a, Atom):
                by_atom[a.id] = max(by_atom.get(a.id, 0), f.rel)
    for c in cands:
        if c.by in ("frontier", "grammar"):
            continue
        atoms = [a for a in c.adds if isinstance(a, Atom)]
        if atoms:
            c.rel = max([by_atom.get(a.id, 0.2) for a in atoms])
        elif not c.rel:
            c.rel = 0.3
