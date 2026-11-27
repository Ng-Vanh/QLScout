from __future__ import annotations

import json
import math
import os

from . import config
from .model import Atom, Candidate, Residual

EXCLUSIVE = ("T", "touch")


def priors_path(lang: str) -> str:
    return os.path.join(config.KNOWLEDGE, "priors", f"{lang}.json")


def load_priors(lang: str) -> dict:
    p = priors_path(lang)
    return json.load(open(p)).get("rates", {}) if os.path.isfile(p) else {}


class Stats:
    """(family, residual kind) -> [reward sum, trials]; persisted in state.json."""

    def __init__(self, d: dict | None = None):
        self.d: dict = {k: list(v) for k, v in (d or {}).items()}

    def key(self, family: str, kind: str) -> str:
        return f"{family}|{kind}"

    def add(self, family: str, kind: str, reward: float) -> None:
        e = self.d.setdefault(self.key(family, kind), [0.0, 0])
        e[0] += reward
        e[1] += 1

    def n(self, family: str) -> int:
        return sum(v[1] for k, v in self.d.items() if k.split("|")[0] == family)

    def total(self) -> int:
        return sum(v[1] for v in self.d.values())

    def rate(self, family: str, kind: str):
        e = self.d.get(self.key(family, kind))
        return e[0] / e[1] if e and e[1] else None

    def to_dict(self) -> dict:
        return self.d


class Scheduler:
    def __init__(self, ctx):
        self.ctx = ctx
        self.priors = load_priors(ctx.case.lang) if ctx.p.use_priors else {}

    # ------------------------------------------------------------ mode
    def mode(self, R: list[Residual]) -> str:
        ctx = self.ctx
        if ctx.incumbent is not None:
            return "INTENSIFY"
        if ctx.stagnation >= ctx.p.stagnation_k:
            return "DIVERSIFY"
        return "EXPLORE"

    # ------------------------------------------------------------ cost and score
    def cost(self, c: Candidate) -> float:
        ctx = self.ctx
        n_bars = max(len([a for a in ctx.space.slot("bar") if not getattr(a, "_dead", False)]), 1)
        bar_runs = 2 * math.ceil(n_bars / max(ctx.p.barrier_batch, 1))
        if c.family == "T":
            return 2.0 + bar_runs
        if c.family == "touch":
            return 0.5 + bar_runs / 2  # no new pair evaluation: touch_arg is already in the tensor
        if c.family in ("class", "source", "library_mode"):
            return 2.0
        n = len([a for a in c.adds if isinstance(a, Atom)])
        return 2.0 if c.family == "form" and any(a.slot == "bar" for a in c.adds) else 0.5 + 0.1 * n

    def prior(self, c: Candidate, R: list[Residual]) -> float:
        kinds = {r.kind for r in R if r.id in c.targets} or {r.kind for r in R}
        vals = [self.priors.get(f"{c.family}|{k}") for k in kinds]
        vals = [v for v in vals if v is not None]
        return max(vals) if vals else 0.5

    def score(self, c: Candidate, R: list[Residual]) -> float:
        st = self.ctx.stats
        N = st.total() + 1
        ucb = self.ctx.p.ucb_c * math.sqrt(math.log(N + 1) / (1 + st.n(c.family)))
        return c.rel * (self.prior(c, R) + ucb) / max(c.cost, 0.1)

    # ------------------------------------------------------------ choice
    def choose(self, cands: list[Candidate], R: list[Residual], share: int, mode: str) -> list[Candidate]:
        """Greedy knapsack by score within the iteration share; exclusive families go alone."""
        ctx = self.ctx
        for c in cands:
            c.cost = self.cost(c)
        if ctx.p.scheduler == "random":  # B7: same space, same tensor, undirected choice
            import random

            rng = random.Random(f"{ctx.p.seed}:{ctx.case.cve}:{len(ctx.history)}")
            ranked = sorted(cands, key=lambda c: c.key())
            rng.shuffle(ranked)
        else:
            ranked = sorted(cands, key=lambda c: -self.score(c, R))
        if mode == "DIVERSIFY" and ranked and ctx.p.scheduler != "random":
            least = min(ranked, key=lambda c: (ctx.stats.n(c.family), -self.score(c, R)))
            ranked.remove(least)
            ranked.insert(0, least)
        if not ranked:
            return []
        if ranked[0].family in EXCLUSIVE:
            return [ranked[0]]
        batch, spent, atoms, fams = [], 0.0, 0, {}
        shared_eval = False  # atom candidates share one evaluation round
        for c in ranked:
            if c.family in EXCLUSIVE:
                continue
            n_atoms = len([a for a in c.adds if isinstance(a, Atom)])
            if atoms + n_atoms > ctx.p.max_new_atoms or len(batch) >= ctx.p.max_batch:
                continue
            extra = c.cost
            if c.family == "atom" and shared_eval:
                extra = 0.1 * n_atoms
            if spent + extra > max(share, 1) and batch:
                continue
            batch.append(c)
            spent += extra
            atoms += n_atoms
            fams[c.family] = fams.get(c.family, 0) + 1
            shared_eval = shared_eval or c.family == "atom"
        return batch

    # ------------------------------------------------------------ credit
    def credit(self, batch: list[dict], before: dict, R_after: list[Residual]) -> list[dict]:
        """Reward each applied candidate whose target residual closed or shrank, or whose atoms entered h°."""
        ctx = self.ctx
        after = {r.id: r.size for r in R_after}
        inc_atoms = set()
        if ctx.incumbent is not None:
            inc_atoms = set(ctx.incumbent["S"]) | set(ctx.incumbent["K"]) | ({ctx.incumbent["b"]} if ctx.incumbent["b"] else set())
        out = []
        for c in batch:
            gained = [t for t in c["targets"] if t in before and (t not in after or after[t] < before[t])]
            used = bool(set(c.get("atom_ids", [])) & inc_atoms)
            reward = 1.0 if gained or used else 0.0
            kinds = {t.split(":")[0] for t in c["targets"]} or {"none"}
            for k in kinds:
                ctx.stats.add(c["family"], k, reward / len(kinds))
            out.append({"cand": c["short"], "reward": reward, "gained": gained, "in_incumbent": used})
        return out
