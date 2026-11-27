from __future__ import annotations

import hashlib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from dataclasses import dataclass, field

from . import config
from .codeql import CodeQL
from .facts import delta_qll, pack_dir
from .lang.base import Adapter
from .model import Atom

NONE = "none"


def _h(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()[:10]



@dataclass
class Tensor:
    """E[side, T, barrier][(source atom, sink atom)] = {(srcLoc, sinkLoc, touch_node, touch_arg)}.

    v2 rows also carry the changed units (callables of dV) a path passes through, for the residual R2
   . Touch is a coordinate chi of the hypothesis: "node" = a path node lies in dV;
    "arg" = additionally, a path node is an argument of a call to a callable of dV (chi node ⊆ chi arg).
    v1 rows (6 columns, from older evidence.jsonl files) are read with touch_arg = touch_node and no units.
    """

    # (side, T, bid) -> (sid, kid) -> set of (src, snk, touch_node, touch_arg)
    cells: dict = field(default_factory=lambda: defaultdict(lambda: defaultdict(set)))
    # (side, T, bid) -> (sid, kid) -> set of changed unit names touched by some path
    units: dict = field(default_factory=lambda: defaultdict(lambda: defaultdict(set)))
    # (side, T, bid) -> (set of source ids, set of sink ids) that were included in some evaluation
    covered: dict = field(default_factory=lambda: defaultdict(lambda: (set(), set())))

    def add_run(self, side: str, T: str, bids: list, sids: list, kids: list, rows: list) -> None:
        for bid in bids:
            cs, ck = self.covered[(side, T, bid)]
            cs.update(sids)
            ck.update(kids)
            self.cells[(side, T, bid)]  # materialize: an empty slice is information too
        for r in rows:
            bid, sid, kid, src, snk, touch = r[:6]
            tn = touch == "true"
            ta = (r[6] == "true") if len(r) > 6 else tn
            self.cells[(side, T, bid)][(sid, kid)].add((src, snk, tn, tn or ta))
            if len(r) > 7 and r[7]:
                self.units[(side, T, bid)][(sid, kid)].update(u for u in r[7].split(",") if u)

    def known(self, side: str, T: str, bid: str, S, K) -> bool:
        cs, ck = self.covered.get((side, T, bid), (set(), set()))
        return set(S) <= cs and set(K) <= ck

    def paths(self, side: str, T: str, bid: str, S, K, chi: str = "node") -> set:
        """Union over the atom pairs (exact under assumption A1, Proposition 1); touch read under chi."""
        cell = self.cells.get((side, T, bid), {})
        arg = chi == "arg"
        out = set()
        for s in S:
            for k in K:
                for src, snk, tn, ta in cell.get((s, k), ()):
                    out.add((src, snk, ta if arg else tn))
        return out

    def touched(self, side: str, T: str, bid: str, S, K) -> set:
        """Changed units (dV callables) traversed by some path of the pairs (S x K)."""
        cell = self.units.get((side, T, bid), {})
        out = set()
        for s in S:
            for k in K:
                out |= cell.get((s, k), set())
        return out

    def pairs_with_flow(self, side: str, T: str, bid: str = NONE, touch_only: bool = True, chi: str = "node") -> set:
        cell = self.cells.get((side, T, bid), {})
        i = 3 if chi == "arg" else 2
        return {sk for sk, ps in cell.items() if any(p[i] for p in ps) or (ps and not touch_only)}

    def slices(self):
        return list(self.cells)


def ends(paths: set, touch_only: bool = False) -> set:
    return {(s, k) for s, k, t in paths if t or not touch_only}


class EvidenceRunner:
    def __init__(self, cve: str, ad: Adapter, cq: CodeQL, deltas: list, dbs: dict, atoms: dict, batch: int = 6):
        self.cve, self.ad, self.cq, self.deltas, self.dbs, self.atoms = cve, ad, cq, deltas, dbs, atoms
        self.batch = batch
        self._lock = threading.Lock()
        self.tensor = Tensor()
        self.names: list = []  # deltaName(): callables changed on either side, set after facts are extracted
        self.path = os.path.join(config.run_dir(cve), "evidence.jsonl")
        self.runs = []
        if os.path.isfile(self.path):
            for line in open(self.path):
                r = json.loads(line)
                self.tensor.add_run(r["side"], r["T"], r["bids"], r["sids"], r["kids"], r["rows"])

    def evaluate(self, side: str, T: str, srcs: list[Atom], snks: list[Atom], bars: list[Atom], with_none: bool = True,
                 tag: str = "") -> None:
        """Fill E[side, T, b] for b in ({none} if with_none) + bars, in batches. Skips slices already covered."""
        sids, kids = [a.id for a in srcs], [a.id for a in snks]
        todo_none = with_none and not self.tensor.known(side, T, NONE, sids, kids)
        todo = [b for b in bars if not self.tensor.known(side, T, b.id, sids, kids)]
        if not todo_none and not todo:
            return
        if not srcs or not snks:
            for bid in ([NONE] if todo_none else []) + [b.id for b in todo]:
                self.tensor.add_run(side, T, [bid], sids, kids, [])
            return
        atoms_text = self.ad.atoms_qll(srcs, snks)
        batches = [todo[i:i + self.batch] for i in range(0, len(todo), self.batch)] or [[]]
        jobs = []
        for bi, batch in enumerate(batches):
            none_here = todo_none and bi == 0
            if not batch and not none_here:
                continue
            q = self.ad.evidence_query(T, batch, atoms_text, with_none=none_here)
            name = f"ev_{side}_{T}_{_h(q)}"
            pdir = pack_dir(self.cve, name)
            self.cq.write_pack(pdir, name, self.ad.pack, {"Delta.qll": delta_qll(self.deltas, side, self.names), "Ev.ql": q})
            jobs.append((os.path.join(pdir, "Ev.ql"), ([NONE] if none_here else []) + [b.id for b in batch]))
        results = self.cq.run_many([j[0] for j in jobs], self.dbs[side], tag=tag or f"evidence:{side}:{T}")
        for (qpath, bids), rows in zip(jobs, results):
            with self._lock:
                self.tensor.add_run(side, T, bids, sids, kids, rows)
                rec = {"side": side, "T": T, "bids": bids, "sids": sids, "kids": kids, "rows": rows, "tag": tag}
                with open(self.path, "a") as f:
                    f.write(json.dumps(rec) + "\n")
                self.runs.append({k: v for k, v in rec.items() if k != "rows"} | {"n_rows": len(rows)})

    def evaluate_both(self, T: str, srcs: list[Atom], snks: list[Atom], bars: list[Atom], with_none: bool = True,
                      tag: str = "") -> None:
        """Evaluate the same slice on both databases in parallel."""
        with ThreadPoolExecutor(max_workers=2) as ex:
            futs = [ex.submit(self.evaluate, side, T, srcs, snks, bars, with_none, f"{tag}:{side}") for side in ("old", "new")]
            for f in futs:
                f.result()

    def sink_apis(self, side: str, snks: list[Atom], srcs: list[Atom]) -> list:
        """Rows (sink atom id, api, arg, location) on one database."""
        q = self.ad.sink_apis_query(self.ad.atoms_qll(srcs, snks))
        name = f"sinkapi_{side}_{_h(q)}"
        pdir = pack_dir(self.cve, name)
        self.cq.write_pack(pdir, name, self.ad.pack, {"Delta.qll": delta_qll(self.deltas, side, self.names), "SinkApis.ql": q})
        return self.cq.run_rows(os.path.join(pdir, "SinkApis.ql"), self.dbs[side], tag=f"sinkapis:{side}")

    def stats(self, side: str, srcs: list[Atom], snks: list[Atom]) -> dict:
        """Number of nodes each atom denotes on one database (used to drop empty atoms and to brief agents)."""
        atoms_text = self.ad.atoms_qll(srcs, snks)
        q = self.ad.stats_query(atoms_text)
        name = f"stats_{side}_{_h(q)}"
        pdir = pack_dir(self.cve, name)
        self.cq.write_pack(pdir, name.replace("_", "-"), self.ad.pack, {"Delta.qll": delta_qll(self.deltas, side, self.names), "Stats.ql": q})
        rows = self.cq.run_rows(os.path.join(pdir, "Stats.ql"), self.dbs[side], tag=f"stats:{side}")
        return {aid: int(c) for _, aid, c in rows}
