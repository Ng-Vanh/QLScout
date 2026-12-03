from __future__ import annotations

from . import analysis, space as spacemod
from .model import Candidate, Residual

GENERIC = ["path-traversal", "command-injection", "code-injection", "sql-injection", "xss", "xxe",
           "unsafe-deserialization", "request-forgery"]


def rules(ctx, R: list[Residual]) -> list[Candidate]:
    # More classes or threat models move UP the lattice: they create new pairs (R2, R2f), but cannot remove the
    # surviving flows of an existing pair (R3), which need narrower sinks, other sources or other barrier forms
    #. Library mode is offered for R3 by the frontier.
    kinds = {r.kind for r in R}
    targets = [r.id for r in R if r.kind in ("R2", "R2f")]
    if not targets:
        return []
    out = []
    sch = spacemod.schemas()
    neighbors = sorted({n for c in ctx.classes for n in sch.get(c, {}).get("neighbors", [])} - set(ctx.classes))
    for c in neighbors:
        out.append(Candidate("class", 1, [c], targets, by="rules", rel=0.5, why="related bug class (CWE labels are imprecise)"))
    for c in GENERIC:
        if c not in ctx.classes and c not in neighbors and c in sch:
            out.append(Candidate("class", 1, [c], targets, by="rules", rel=0.2, why="generic taint class"))
    srcs = sorted(set(ctx.ad.vocab["sources"]) - set(ctx.sources_added))
    if srcs and "R2" in kinds:
        out.append(Candidate("source", 1, srcs, targets, by="rules", rel=0.4,
                             why="other threat models: files, environment, databases, sensitive data"))
    if not ctx.library_mode and "R2" in kinds:
        out.append(Candidate("library_mode", 1, ["param_public"], targets, by="rules", rel=0.5,
                             why="in a library, untrusted data enters through public API parameters"))
    return out


def agent_needed(ctx, base: list[Candidate]) -> bool:
    """The Proposer is the expensive generator (PF-1b): call it at most `proposer_max_calls` times per case, and only
    for the first proposal of the case (A7: what the frontier cannot reach), after an iteration without credit, or
    when the frontier and the rules have nothing left at the current radius and level."""
    if getattr(ctx, "agent_calls", 0) >= ctx.p.proposer_max_calls:
        return False
    return getattr(ctx, "agent_calls", 0) == 0 or ctx.stagnation >= 1 or not base


def propose(ctx, R: list[Residual], mode: str, policy, allow_agent: bool = True) -> tuple[list[Candidate], list[Candidate]]:
    """All candidates of this iteration (before pruning) and the frontier used to compute relevance.
    `allow_agent` is False once the agent was already asked in this iteration (radius/level escalation)."""
    front = analysis.frontier(ctx, R, ctx.radius, ctx.level) if ctx.p.use_frontier else []
    cands = list(front)
    cands += rules(ctx, R)
    agent = getattr(policy, "propose", None)
    if agent is not None and allow_agent and agent_needed(ctx, cands):
        ctx.agent_calls = getattr(ctx, "agent_calls", 0) + 1
        cands += agent(ctx, R, front, mode) or []
    analysis.relevance(ctx, cands, front)
    return cands, front
