from __future__ import annotations

import json
import os

from .. import config, facts as factsmod, space as spacemod
from ..evidence import NONE, ends
from ..prepare import tree_dir

TOOLS: dict = {}


def tool(name: str, layer: str, description: str, params: dict | None = None, required: list | None = None):
    def deco(fn):
        TOOLS[name] = {"fn": fn, "layer": layer,
                       "schema": {"name": name, "description": f"[{layer}] {description}",
                                  "parameters": {"type": "object", "properties": params or {}, "required": required or []}}}
        return fn
    return deco


def schemas(names: list[str]) -> list[dict]:
    return [TOOLS[n]["schema"] for n in names]


def call(ctx, name: str, args: dict):
    if name not in TOOLS:
        return {"error": f"unknown tool {name}"}
    return TOOLS[name]["fn"](ctx, **args)


def _meta(ctx) -> dict:
    return json.load(open(os.path.join(config.case_dir(ctx.case.cve), "prepared.json")))


# ------------------------------------------------------------------ L0
@tool("case_info", "L0", "CVE id, language, CWE label (may be wrong) and advisory text.")
def case_info(ctx):
    c = ctx.case
    return {"cve": c.cve, "language": c.lang, "cwe": c.cwe, "advisory": c.advisory[:4000]}


def _hunks(ctx) -> list[dict]:
    """Split the stored diff into hunks: {id, file, header, added, removed, text}."""
    text = open(os.path.join(config.case_dir(ctx.case.cve), "diff.patch")).read()
    out, cur_file, cur = [], "", None
    for line in text.splitlines():
        if line.startswith("diff --git "):
            cur_file = line.split(" b/", 1)[-1]
            cur = None
            continue
        if line.startswith("@@"):
            cur = {"id": len(out), "file": cur_file, "header": line, "added": 0, "removed": 0, "lines": [line]}
            out.append(cur)
            continue
        if cur is not None and not line.startswith(("---", "+++", "index ")):
            cur["lines"].append(line)
            cur["added"] += line.startswith("+")
            cur["removed"] += line.startswith("-")
    return out


@tool("diff_index", "L0", "Index of the diff: one entry per hunk (id, file, header, lines added/removed) plus, per "
      "file, the changed callables and how many evidence paths start or end in that file. Read hunks with read_diff.")
def diff_index(ctx):
    hunks = _hunks(ctx)
    files: dict = {}
    for h in hunks:
        f = files.setdefault(h["file"], {"hunks": [], "added": 0, "removed": 0})
        f["hunks"].append(h["id"])
        f["added"] += h["added"]
        f["removed"] += h["removed"]
    for side in ("old", "new"):
        for c in factsmod.delta_callables(ctx.facts.get(side, {}).get("delta", [])):
            if c["file"] in files:
                files[c["file"]].setdefault("callables", set()).add(c["name"])
    t = getattr(ctx.runner, "tensor", None)
    if t is not None:
        for cell in t.cells.values():
            for paths in cell.values():
                for path in paths:
                    for loc in path[:2]:  # (source loc, sink loc, touch, ...)
                        f = loc.rsplit(":", 1)[0]
                        if f in files:
                            files[f]["evidence_paths"] = files[f].get("evidence_paths", 0) + 1
    for f in files.values():
        f["callables"] = sorted(f.get("callables", []))
    return {"hunks": [{k: h[k] for k in ("id", "file", "header", "added", "removed")} for h in hunks][:300],
            "files": files, "total_hunks": len(hunks)}


@tool("read_diff", "L0", "Read diff hunks by id (from diff_index) or all hunks of one file, paginated.",
      {"hunks": {"type": "array", "items": {"type": "integer"}}, "file": {"type": "string"},
       "page": {"type": "integer", "description": "0-based page of 120 lines"}})
def read_diff(ctx, hunks: list | None = None, file: str = "", page: int = 0):
    sel = [h for h in _hunks(ctx) if (hunks and h["id"] in hunks) or (file and h["file"] == file)]
    if not sel and not hunks and not file:
        sel = _hunks(ctx)
    lines = []
    for h in sel:
        lines.append(f"### hunk {h['id']} in {h['file']}")
        lines += h["lines"]
    per = 120
    chunk = lines[page * per:(page + 1) * per]
    return {"page": page, "pages": (len(lines) + per - 1) // per, "diff": "\n".join(chunk)}


@tool("read_code", "L0", "Read lines of a source file from the vulnerable ('old') or fixed ('new') version.",
      {"side": {"type": "string", "enum": ["old", "new"]}, "file": {"type": "string"},
       "start": {"type": "integer"}, "end": {"type": "integer"}}, ["side", "file"])
def read_code(ctx, side: str, file: str, start: int = 1, end: int = 0):
    meta = _meta(ctx)
    root = tree_dir(ctx.case, meta[side])
    path = os.path.normpath(os.path.join(root, file))
    if not path.startswith(root) or not os.path.isfile(path):
        return {"error": "file not found"}
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    end = min(end or start + 80, start + 200, len(lines))
    return {"file": file, "side": side, "code": "\n".join(f"{i}: {lines[i - 1]}" for i in range(max(start, 1), end + 1))}


# ------------------------------------------------------------------ L1
@tool("list_changed_callables", "L1", "Callables (methods/functions) whose body the diff changes, on each side.")
def list_changed_callables(ctx):
    return {side: factsmod.delta_callables(ctx.facts.get(side, {}).get("delta", [])) for side in ("old", "new")}


@tool("list_check_sites", "L1", "Checks on changed lines (conditions and throwing check calls) with the public "
      "operations each applies to each variable (repo helpers already inlined) and string constants.",
      {"side": {"type": "string", "enum": ["old", "new"]}})
def list_check_sites(ctx, side: str = "new"):
    return factsmod.check_sites(ctx.facts.get(side, {}).get("checks", []))[:40]


@tool("list_external_calls", "L1", "Calls to APIs outside the repository made inside the changed callables. "
      "Each entry has an integer `call_id` used to propose source/sink atoms.",
      {"side": {"type": "string", "enum": ["old", "new"]}})
def list_external_calls(ctx, side: str = "old"):
    calls = factsmod.external_calls(ctx.facts.get(side, {}).get("calls", []))
    return [{"call_id": i, "side": side, **c} for i, c in enumerate(calls)][:50]


@tool("search_callables", "L1", "Search every callable invoked anywhere in the code base (repository code and "
      "external libraries) by case-insensitive name fragments. Returns ids usable to propose atoms.",
      {"query": {"type": "string", "description": "space-separated fragments, all must match the qualified name"},
       "origin": {"type": "string", "enum": ["any", "repo", "external"]},
       "side": {"type": "string", "enum": ["old", "new"]}}, ["query"])
def search_callables(ctx, query: str, origin: str = "any", side: str = "old"):
    words = [w.lower() for w in query.split() if w]
    rows = factsmod.callables(ctx.facts.get(side, {}).get("callables", []))
    hits = [c for c in rows if all(w in c["name"].lower() for w in words) and origin in ("any", c["origin"])]
    hits.sort(key=lambda c: -c["call_sites"])
    return {"side": side, "matches": len(hits), "callables": hits[:40]}


# ------------------------------------------------------------------ L2
@tool("list_bug_classes", "L2", "Bug classes known to the system with their CWE ids (short form).")
def list_bug_classes(ctx):
    return {k: {"cwes": v["cwes"], "sink_kinds": v["sink_kinds"]} for k, v in spacemod.schemas().items()}


@tool("get_bug_class", "L2", "Full description of one bug class: sink kinds, typical sources, related classes, notes.",
      {"id": {"type": "string"}}, ["id"])
def get_bug_class(ctx, id: str):  # noqa: A002 - tool argument name
    return spacemod.schemas().get(id) or {"error": "unknown class"}


@tool("list_vocabulary", "L2", "Source threat models and sink kinds available for this language.")
def list_vocabulary(ctx):
    v = ctx.ad.vocab
    kinds = sorted(set(v["sinks"]) | {e["kind"] for e in v.get("extra_sinks", [])})
    return {"sources": sorted(v["sources"]), "sink_kinds": kinds, "library_mode": "parameters of public API callables"}


# ------------------------------------------------------------------ L4
@tool("evidence_summary", "L4", "Current evidence: for each (source atom, sink atom) pair, alerts on the vulnerable "
      "(old) and fixed (new) version, and how many of them pass through the changed callables (touch).")
def evidence_summary(ctx):
    from ..search import summarize_tensor

    s = summarize_tensor(ctx)
    s["atoms"] = {"sources": [a.short() for a in ctx.srcs()], "sinks": [a.short() for a in ctx.snks()]}
    s["dropped_empty_atoms"] = [a.short() for a in ctx.space.atoms.values() if getattr(a, "_dead", False)]
    return s


@tool("pair_detail", "L4", "Sample source and sink locations for one (source atom, sink atom) pair.",
      {"source": {"type": "string"}, "sink": {"type": "string"}}, ["source", "sink"])
def pair_detail(ctx, source: str, sink: str):
    a = {x.short(): x.id for x in ctx.space.atoms.values()}
    if source not in a or sink not in a:
        return {"error": "use the short atom names from evidence_summary"}
    out = {}
    for side in ("old", "new"):
        ps = ctx.runner.tensor.paths(side, ctx.T, NONE, [a[source]], [a[sink]])
        out[side] = sorted({f"{s} -> {k}{' (touch)' if t else ''}" for s, k, t in ps})[:15]
    return out


# ------------------------------------------------------------------ L5 search state (RGX)
@tool("list_residuals", "L5", "Open residuals of the search: what the evidence leaves unexplained (R2 changed code not "
      "reached, R2f flows that miss it, R3 flows that survive every barrier on the fixed version, R5 barriers that "
      "cut the vulnerable flows, RS1 too many alerts, RV verification failed, Rq quality issues of the incumbent).")
def list_residuals(ctx):
    return [{"id": r.id, "kind": r.kind, "size": r.size} for r in ctx.residuals]


@tool("residual_detail", "L5", "Locations and data of one residual (pairs, surviving paths, untouched callables, ...).",
      {"id": {"type": "string"}}, ["id"])
def residual_detail(ctx, id: str):  # noqa: A002 - tool argument name
    for r in ctx.residuals:
        if r.id == id:
            return r.to_dict()
    return {"error": f"no open residual {id}; see list_residuals"}


@tool("list_frontier", "L5", "Candidates the system already enumerates next to the changed code for a residual "
      "(do not repeat them; propose what they miss).", {"id": {"type": "string"}})
def list_frontier(ctx, id: str = ""):
    rows = [c for c in ctx.frontier_cache if not id or id in c.targets]
    return [{"family": c.family, "adds": c.short(), "rel": c.rel, "radius": c.radius, "why": c.why} for c in rows[:40]]


@tool("list_forms", "L5", "Forms of the hypothesis language (built-in and level-2 forms with their derivation), the "
      "monotone primitives of the grammar, and the fact tables usable for grounding.")
def list_forms(ctx):
    reg = ctx.forms
    return {"level_open": ctx.level, "builtin": sorted(reg.builtin), "forms": {n: {k: f[k] for k in ("slot", "level", "doc", "params", "def", "ground")} for n, f in reg.forms.items()},
            "primitives": {n: {"type": p["type"], "args": p["args"]} for n, p in reg.primitives.items()},
            "combinators": reg.combinators, "fact_tables": sorted(ctx.facts.get("old", {}))}


@tool("incumbent", "L5", "The best verified solution so far (if any) and its quality issues.")
def incumbent(ctx):
    if ctx.incumbent is None:
        return {"incumbent": None}
    from ..exploit import issues

    return {"incumbent": ctx.describe(ctx.incumbent), "issues": issues(ctx, ctx.incumbent)}
