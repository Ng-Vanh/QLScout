from __future__ import annotations

import json
import os
from collections import defaultdict

from . import config, diff as diffmod
from .codeql import CodeQL
from .lang.base import Adapter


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


def run_facts(cve: str, side: str, db: str, deltas: list, ad: Adapter, cq: CodeQL) -> dict:
    out_dir = os.path.join(config.case_dir(cve), "facts", side)
    os.makedirs(out_dir, exist_ok=True)
    files = {"Delta.qll": delta_qll(deltas, side)}
    for name in ad.FACT_QUERIES:
        files[f"F_{name}.ql"] = ad.fact_query(name)
    pdir = pack_dir(cve, f"facts_{side}")
    cq.write_pack(pdir, f"facts-{side}", ad.pack, files)
    names = list(ad.FACT_QUERIES)
    all_rows = cq.run_many([os.path.join(pdir, f"F_{n}.ql") for n in names], db, tag=f"facts:{side}")
    res = {}
    for name, rows in zip(names, all_rows):
        # atomic: two runs of the same case (e.g. with and without LLM) share this cache and may read it meanwhile
        tmp = os.path.join(out_dir, f".{name}.{os.getpid()}.tmp")
        with open(tmp, "w") as f:
            json.dump(rows, f, indent=0)
        os.replace(tmp, os.path.join(out_dir, f"{name}.json"))
        res[name] = rows
    return res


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
