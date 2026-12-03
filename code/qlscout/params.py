from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields

from . import config


@dataclass
class SearchParams:
    budget: int = 40  # CodeQL evaluations allowed in THIS run (cache hits are free, so resuming is cheap)
    query_timeout: int = 1200  # seconds per CodeQL invocation; a timeout caps the propagation level (cost bound)
    facts_timeout: int = 14400  # Tier I fact extraction (once per database, cached; preparation, not search budget)
    fp_budget: int = 20  # S1: max alerts on the vulnerable version
    t_levels: list = field(default_factory=lambda: ["T0", "T1", "T2"])  # propagation levels the search may use
    iterations: int = 8  # exploit/explore iterations (each: verify the best hypothesis, then grow the space)
    improve_rounds: int = 1  # explore rounds spent improving an incumbent that still has quality issues
    iter_min_budget: int = 4  # minimum evaluations per iteration (otherwise an even split of what is left)
    descend: bool = True  # barrier descend from atoms that fail H3 (assumption A4); off = ablation
    descend_max: int = 3  # barrier atoms descended per round
    descend_exact: bool = True  # test every minimal discriminating subset in one batch (Lemma 2); off = ablation
    exact_max: int = 12  # cap on those subsets per barrier group
    frontier_r3_sources: bool = True  # frontier offers sources near dV for R3 too (A7); off = ablation
    radius_max: int = 1  # frontier radius around the changed region (callgraph facts reach distance 1)
    level_max: int = 3  # highest level of the hypothesis language: 1 instances, 2 forms, 3 structure (T, touch)
    proposals_k: int = 5  # proposals asked from the agent per iteration
    ucb_c: float = 0.5  # exploration weight of the UCB term
    stagnation_k: int = 2  # iterations without credit before DIVERSIFY (and level escalation if exhausted)
    max_new_atoms: int = 24  # atoms added per batch
    max_batch: int = 12  # candidates per batch
    frontier_per_residual: int = 12  # instances of a level-2 form offered per residual
    use_frontier: bool = True  # frontier generator (completeness without LLM, Theorem 2); off = ablation E10
    use_hard_prune: bool = True  # Proposition 10 pruning; off = ablation E7
    use_priors: bool = True  # family priors learned on dev (knowledge/priors); off = ablation
    verify_top: int = 3  # candidates verified by a real run per round
    barrier_batch: int = 6  # barrier configurations per CodeQL evaluation
    barrier_pairs: int = 4  # guard pairs per barrier query (cheapest first; a timed-out group is skipped)
    max_ops: int = 10  # ops kept per check site when building the most specific barrier atom
    max_consts: int = 3  # string constants kept per check site
    refine: bool = True  # split kind-level sinks into the API sinks seen on paths through the changed code
    refine_max: int = 12  # refined API atoms per kind atom
    relax: bool = True  # greedy barrier relaxation (Proposition 3); off = ablation
    relax_beam: int = 2  # heads kept per relaxation step
    verify_reserve: int = 4  # evaluations kept back for verification when the search budget runs out
    generalize: bool = True  # greedy S/K generalization on the tensor; off = ablation
    generalize_support: bool = True  # only add atoms that explain at least one more vulnerable path
    prune_empty: bool = False  # count nodes per atom first (2 extra evaluations); only useful for agent briefing
    llm: bool = True  # use role agents (falls back to the deterministic policy without an API key)
    scheduler: str = "rgx"  # rgx = score/UCB/knapsack; random = uniform choice among admissible candidates (B7)
    seed: int = 0  # seed of the random scheduler
    db_clone: str = ""  # run on private clones <db>@<name> of the databases (parallel runs); "" = shared
    resume: bool = True  # keep evidence, atoms and search state from previous runs of the same case
    agent_steps: dict = field(default_factory=dict)  # role -> max tool steps override
    wall_clock_s: int = 6900  # search wall-clock cap (after facts): past it the run concludes `cost` (120 min/case)
    proposer_max_calls: int = 3  # Proposer sessions per case (at most one per iteration, only when needed; PF-1b)
    llm_roles: str = "all"  # roles that use the LLM: all | none | analyst | modeler | proposer (role ablation L2-L4)
    use_composite_barrier: bool = True  # Path 1: two-atom barriers b1 or b2 when no single barrier is feasible
    composite_top: int = 3  # composite barriers verified per guard pair group (ranked on the tensor)
    use_cmp_ops: bool = True  # Path 1: comparison / literal-only check operations (__cmp_null__, __cmp_eq__, ...)
    use_h4: bool = True  # acceptance constraint H4 (barrier is causal); off = ablation C1
    use_h5: bool = True  # acceptance constraint H5 (barrier keeps the vulnerable flows); off = ablation C2
    use_verify: bool = True  # real-run verification of the chosen hypothesis; off = ablation C4 (trust the tensor)

    @classmethod
    def load(cls, path: str | None = None, overrides: list[str] | None = None) -> "SearchParams":
        data = json.load(open(path or os.path.join(config.PKG, "params.json")))
        names = {f.name for f in fields(cls)}
        p = cls(**{k: v for k, v in data.items() if k in names})
        for item in overrides or []:
            p.set(item)
        return p

    def set(self, item: str) -> None:
        """Apply `key=value`; the value is parsed as JSON when possible (`budget=60`, `t_levels=["T0"]`)."""
        key, _, raw = item.partition("=")
        key = key.strip()
        if key not in {f.name for f in fields(self)}:
            raise KeyError(f"unknown search parameter: {key}")
        try:
            val = json.loads(raw)
        except json.JSONDecodeError:
            val = raw
        setattr(self, key, val)

    def to_dict(self) -> dict:
        return asdict(self)
