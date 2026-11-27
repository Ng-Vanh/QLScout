from __future__ import annotations

import math
import random


def mcnemar(a: list[bool], b: list[bool]) -> dict:
    """Exact (binomial) McNemar on paired outcomes. Returns discordant counts and the two-sided p-value."""
    n01 = sum(1 for x, y in zip(a, b) if not x and y)
    n10 = sum(1 for x, y in zip(a, b) if x and not y)
    n = n01 + n10
    if n == 0:
        return {"b_only": n01, "a_only": n10, "p": 1.0}
    k = min(n01, n10)
    p = 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return {"a_only": n10, "b_only": n01, "p": min(1.0, p)}


def bootstrap_ci(xs: list[float], stat=None, n: int = 10000, alpha: float = 0.05, seed: int = 2026) -> tuple:
    stat = stat or (lambda v: sum(v) / len(v))
    if not xs:
        return (None, None)
    rng = random.Random(seed)
    vals = sorted(stat([xs[rng.randrange(len(xs))] for _ in xs]) for _ in range(n))
    return (round(vals[int(alpha / 2 * n)], 4), round(vals[int((1 - alpha / 2) * n) - 1], 4))


def wilcoxon(a: list[float], b: list[float]) -> dict:
    """Wilcoxon signed-rank (scipy when available, else normal approximation with tie correction)."""
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None and not _inf(x) and not _inf(y)]
    try:
        from scipy.stats import wilcoxon as w

        d = [x - y for x, y in pairs]
        if not any(d):
            return {"n": len(pairs), "p": 1.0}
        r = w([x for x, _ in pairs], [y for _, y in pairs])
        return {"n": len(pairs), "stat": float(r.statistic), "p": float(r.pvalue)}
    except ImportError:
        d = [x - y for x, y in pairs if x != y]
        n = len(d)
        if n == 0:
            return {"n": len(pairs), "p": 1.0}
        order = sorted(range(n), key=lambda i: abs(d[i]))
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and abs(d[order[j + 1]]) == abs(d[order[i]]):
                j += 1
            for k in range(i, j + 1):
                ranks[order[k]] = (i + j) / 2 + 1
            i = j + 1
        wp = sum(r for r, x in zip(ranks, d) if x > 0)
        mu = n * (n + 1) / 4
        sd = math.sqrt(n * (n + 1) * (2 * n + 1) / 24)
        z = (wp - mu) / sd
        return {"n": len(pairs), "stat": wp, "p": math.erfc(abs(z) / math.sqrt(2))}


def holm(ps: dict) -> dict:
    """Holm-Bonferroni adjusted p-values for a family {name: p}."""
    items = sorted(ps.items(), key=lambda kv: kv[1])
    m = len(items)
    out, run = {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def _inf(x) -> bool:
    return isinstance(x, float) and math.isinf(x)
