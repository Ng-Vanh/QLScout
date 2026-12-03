from __future__ import annotations

import json
import logging
import os
import threading
import time
from collections import defaultdict

from . import config, diff as diffmod
from .codeql import CodeQL, QueryTimeout
from .lang.base import Adapter

log = logging.getLogger(__name__)


def pack_dir(cve: str, name: str) -> str:
    return os.path.join(config.case_dir(cve), "packs", name)


def delta_qll(deltas: list, side: str, names: list | None = None) -> str:
    return diffmod.ql_changed_lines(deltas, side, names)


def delta_names(cve: str) -> list:
    """Qualified names of callables changed on either side (from the `delta` facts of both databases)."""
    out = set()
    for side in ("old", "new"):
        for r in load(cve, side).get("delta", []):
            out.add(r[0])
    return sorted(out)


#: tables every search needs (a timeout here refuses the case with reason `cost`); module_calls and field_writes are
#: cheap frontier tables: they ride in the same CodeQL process (a separate process costs ~2 min of JVM start and
#: query compilation on a large repository, more than their evaluation)
TIER1 = ("delta", "checks", "calls", "delta_params", "callgraph", "callables", "module_calls", "field_writes")
#: expensive frontier tables: one batch under tier2_timeout(), then each alone on timeout; a table that still times
#: out is left empty and the facts are marked partial (the search goes on with the other tables)
TIER2 = ("delta_checks", "field_inits")
def tier2_timeout() -> int:
    """Seconds for the Tier II batch (and for each table alone after a batch timeout); read at every call."""
    return int(os.environ.get("QLSCOUT_TIER2_TIMEOUT", "1800"))
PARTIAL = "partial.txt"


def _write_table(out_dir: str, name: str, rows: list) -> None:
    # atomic: two runs of the same case (e.g. with and without LLM) share this cache and may read it meanwhile
    tmp = os.path.join(out_dir, f".{name}.{os.getpid()}.{threading.get_ident()}.tmp")
    with open(tmp, "w") as f:
        json.dump(rows, f, indent=0)
    os.replace(tmp, os.path.join(out_dir, f"{name}.json"))


def run_facts(cve: str, side: str, db: str, deltas: list, ad: Adapter, cq: CodeQL) -> dict:
    """Extract the fact tables of one database. Tier I runs in one CodeQL process under the caller's timeout
    (`QueryTimeout` propagates); each Tier II query runs alone under tier2_timeout() and is left empty on timeout
    (recorded in facts/<side>/partial.txt and as a `.timeout` marker in the result cache, so every configuration
    sharing that cache sees the same partial facts without waiting again)."""
    out_dir = os.path.join(config.case_dir(cve), "facts", side)
    os.makedirs(out_dir, exist_ok=True)
    files = {"Delta.qll": delta_qll(deltas, side)}
    for name in ad.FACT_QUERIES:
        files[f"F_{name}.ql"] = ad.fact_query(name)
    pdir = pack_dir(cve, f"facts_{side}")
    cq.write_pack(pdir, f"facts-{side}", ad.pack, files)
    qpath = {n: os.path.join(pdir, f"F_{n}.ql") for n in ad.FACT_QUERIES}
    tier1 = [n for n in TIER1 if n in qpath] + [n for n in qpath if n not in TIER1 and n not in TIER2]
    tier2 = [n for n in TIER2 if n in qpath]
    res: dict = {}
    t = time.time()
    for name, rows in zip(tier1, cq.run_many([qpath[n] for n in tier1], db, tag=f"facts:{side}")):
        _write_table(out_dir, name, rows)
        res[name] = rows
    log.info("facts %s %s tier I: %.0fs", cve, side, time.time() - t)
    partial = []
    t2 = tier2_timeout()
    markers = {n: cq.cache_path(qpath[n], db)[: -len(".json")] + ".timeout" for n in tier2}

    def timed_out_before(n: str) -> bool:  # a marker counts only if written under at least the current limit
        try:
            return os.path.isfile(markers[n]) and int(open(markers[n]).read().strip() or 0) >= t2
        except ValueError:
            return False

    todo = [n for n in tier2 if not timed_out_before(n)]
    partial += [n for n in tier2 if n not in todo]
    got: dict = {}
    if todo:
        t = time.time()
        try:  # one process: compiled together, shared evaluation
            got = dict(zip(todo, cq.run_many([qpath[n] for n in todo], db, tag=f"facts2:{side}", timeout=t2)))
            log.info("facts %s %s tier II: %.0fs", cve, side, time.time() - t)
        except QueryTimeout:
            log.info("facts %s %s tier II batch timed out after %.0fs: one query at a time", cve, side, time.time() - t)
            for name in todo if len(todo) > 1 else []:
                t = time.time()
                try:
                    got[name] = cq.run_many([qpath[name]], db, tag=f"facts2:{side}:{name}", timeout=t2)[0]
                except QueryTimeout:
                    pass
                log.info("facts %s %s %s: %.0fs%s", cve, side, name, time.time() - t, "" if name in got else " (timeout, empty)")
    for name in tier2:
        if name in todo and name not in got:
            partial.append(name)
            with open(markers[name], "w") as f:
                f.write(str(t2))
        rows = got.get(name, [])
        _write_table(out_dir, name, rows)
        res[name] = rows
    with open(os.path.join(out_dir, PARTIAL), "w") as f:
        f.write("\n".join(partial))
    return res


def partial(cve: str) -> dict:
    """Tier II tables left empty by a timeout, per side (empty dict: complete facts)."""
    out = {}
    for side in ("old", "new"):
        p = os.path.join(config.case_dir(cve), "facts", side, PARTIAL)
        if os.path.isfile(p):
            names = [x for x in open(p).read().split() if x]
            if names:
                out[side] = names
    return out


def load(cve: str, side: str) -> dict:
    d = os.path.join(config.case_dir(cve), "facts", side)
    return {f[:-5]: json.load(open(os.path.join(d, f))) for f in os.listdir(d) if f.endswith(".json")} if os.path.isdir(d) else {}


# ------------------------------------------------------------------ views over raw rows
def check_sites(rows: list) -> list[dict]:
    """Group `checks` rows into sites: {site, mode, callable, ops_by_var: {var: [ops]}, consts: [..]}."""
    sites: dict = {}
    for site, mode, kind, var, val, callable_ in rows:
        s = sites.setdefault((site, mode), {"site": site, "mode": mode, "callable": callable_,
                                             "ops_by_var": defaultdict(set), "consts": set()})
        if kind == "op":
            s["ops_by_var"][var].add(val)
        else:
            s["consts"].add(val)
    out = []
    for s in sites.values():
        out.append({**s, "ops_by_var": {k: sorted(v) for k, v in s["ops_by_var"].items()}, "consts": sorted(s["consts"])})
    return out


def external_calls(rows: list) -> list[dict]:
    """Unique external callables invoked inside changed callables, with the argument positions seen."""
    by: dict = {}
    for api, i, nargs, file, line, callable_ in rows:
        e = by.setdefault(api, {"api": api, "args": set(), "sites": []})
        e["args"].add(int(i))
        if len(e["sites"]) < 3:
            e["sites"].append(f"{file}:{line} in {callable_}")
    return [{**e, "args": sorted(e["args"])} for e in by.values()]


def callables(rows: list) -> list[dict]:
    """Every callee of the code base (repo and external), with an id stable for a given database."""
    out = [{"id": i, "name": r[0], "origin": r[1], "max_args": int(r[2]), "call_sites": int(r[3])} for i, r in enumerate(sorted(rows))]
    return out


def delta_callables(rows: list) -> list[dict]:
    return [{"name": r[0], "file": r[1], "start": int(r[2]), "end": int(r[3])} for r in rows]
