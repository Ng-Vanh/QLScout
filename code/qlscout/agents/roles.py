from __future__ import annotations

import json
import os
import time

from .. import config, facts as factsmod, space as spacemod
from ..model import Atom
from . import tools as toolmod
from .llm import LLMConfig, run_agent

ROLES = json.load(open(os.path.join(os.path.dirname(__file__), "agents.json")))
FAMILIES = ("atom", "class", "source", "library_mode", "form", "T", "touch")
FAMILY_LEVEL = {"atom": 1, "class": 1, "source": 1, "library_mode": 1, "form": 2, "T": 1, "touch": 3}


def _prompt(name: str) -> str:
    return open(os.path.join(config.PROMPTS, name), encoding="utf-8").read()


# ------------------------------------------------------------------ output schemas
ATOM_ITEM = {
    "type": "object",
    "properties": {
        "call_id": {"type": ["integer", "null"], "description": "id from list_external_calls"},
        "callable_id": {"type": ["integer", "string", "null"],
                        "description": "id from search_callables (or its exact qualified name)"},
        "side": {"type": "string", "enum": ["old", "new"]},
        "role": {"type": "string", "enum": ["sink", "source", "source_param"]},
        "arg": {"type": ["integer", "null"], "description": "argument index: sinks (-1 = receiver) and source_param"},
        "kind": {"type": "string", "description": "short label"},
        "why": {"type": "string"},
    },
    "required": ["call_id", "callable_id", "side", "role", "arg", "kind", "why"],
    "additionalProperties": False,
}


def _arr(items: dict) -> dict:
    return {"type": "array", "items": items}


def _enum(values) -> dict:
    vals = sorted(set(values))
    return {"type": "string", "enum": vals} if vals else {"type": "string"}


def _obj(props: dict) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def allowed_families(ctx) -> list:
    """Families an agent may propose now: open level, and not provably useless."""
    out = []
    for f in FAMILIES:
        if FAMILY_LEVEL[f] > ctx.level:
            continue
        if f == "T" and not ctx.next_T():
            continue
        if f == "library_mode" and ctx.library_mode:
            continue
        if f == "touch" and ctx.chi != "node":
            continue
        out.append(f)
    return out


FORM_DEF = {"type": ["object", "null"], "description": "new form (family form only): {name, slot, params, def, ground, "
            "repo_params, residuals}; see list_forms for the grammar"}


def output_schema(kind: str, ctx) -> dict:
    classes = _enum(spacemod.schemas())
    sources = _enum(ctx.ad.vocab["sources"])
    if kind == "analyst":
        kinds = list(ctx.ad.vocab["sinks"]) + [e["kind"] for e in ctx.ad.vocab.get("extra_sinks", [])]
        return _obj({"classes": _arr(classes), "sink_kinds": _arr(_enum(kinds)), "sources": _arr(sources),
                     "library_mode": {"type": "boolean"}, "rationale": {"type": "string"}})
    if kind == "atoms":
        return _obj({"atoms": _arr(ATOM_ITEM)})
    if kind == "proposals":
        targets = _enum([r.id for r in ctx.residuals])
        item = _obj({"targets": _arr(targets), "family": _enum(allowed_families(ctx)), "atoms": _arr(ATOM_ITEM),
                     "classes": _arr(classes), "sources": _arr(sources), "form_name": {"type": ["string", "null"]},
                     "form": FORM_DEF, "why": {"type": "string"}})
        return _obj({"diagnosis": {"type": "string", "description": "what blocks the search, from the residuals"},
                     "proposals": _arr(item)})
    raise KeyError(kind)


# ------------------------------------------------------------------ prefetched context (PF-1b, T2)
DIFF_INLINE = 8000  # characters of diff put in the prompt; larger diffs get the hunk index (read_diff pages them)


def _diff_view(ctx) -> dict:
    text = open(os.path.join(config.case_dir(ctx.case.cve), "diff.patch"), errors="replace").read()
    if len(text) <= DIFF_INLINE:
        return {"diff": text}
    try:
        idx = toolmod.diff_index(ctx)
    except Exception as e:  # noqa: BLE001 - prefetching must never stop the search
        return {"diff": text[:DIFF_INLINE] + "...(truncated; read the rest with read_diff)", "note": str(e)[:200]}
    return {"diff_index": {"hunks": idx["hunks"][:80], "total_hunks": idx["total_hunks"],
                           "files": {f: {k: v for k, v in x.items() if k != "hunks"} for f, x in list(idx["files"].items())[:40]}},
            "note": f"diff of {len(text)} characters: read hunks with read_diff"}


def _context(ctx, role: str) -> dict:
    """What the role would otherwise fetch with several tool calls, in one message (each call resends the whole
    conversation, so prefetching is far cheaper than exploring)."""
    out = {"case": toolmod.case_info(ctx), **_diff_view(ctx), "changed_callables": toolmod.list_changed_callables(ctx)}
    if role == "analyst":
        out["check_sites_new"] = toolmod.list_check_sites(ctx, "new")[:20]
        out["bug_classes"] = toolmod.list_bug_classes(ctx)
        out["vocabulary"] = toolmod.list_vocabulary(ctx)
    elif role == "modeler":
        out["external_calls_old"] = toolmod.list_external_calls(ctx, "old")[:40]
        out["bug_class_details"] = {c: spacemod.schemas().get(c) for c in ctx.classes[:4]}
        out["vocabulary"] = toolmod.list_vocabulary(ctx)
    return out


def _safe(fn) -> dict:
    """Prefetched context is an optimization: on any error the agent still runs (and can use its tools)."""
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        return {"context_error": str(e)[:200]}


def _safe_context(ctx, role: str) -> dict:
    return _safe(lambda: _context(ctx, role))


def _evidence(ctx) -> dict:
    from ..search import summarize_tensor

    s = summarize_tensor(ctx)
    pairs = sorted(s.get("pairs", []), key=lambda p: (-p["touch_old"], -p["alerts_old"]))
    return {"T": s.get("T"), "chi": s.get("chi"), "pairs": pairs[:20], "n_pairs": len(pairs)}


def _issues(ctx) -> list:
    if ctx.incumbent is None:
        return []
    from ..exploit import issues

    return issues(ctx, ctx.incumbent)


# ------------------------------------------------------------------ grounding
def _lookup(rows: list, key: str, ref, what: str):
    """Resolve an id (int or digit string) or an exact name to a row. Returns (row, error)."""
    if isinstance(ref, bool) or ref is None:
        return None, f"missing {what}"
    if isinstance(ref, int) or (isinstance(ref, str) and ref.strip().lstrip("-").isdigit()):
        i = int(ref)
        if 0 <= i < len(rows):
            return rows[i], None
        return None, f"{what} {i} does not exist (valid: 0..{len(rows) - 1})"
    name = str(ref).strip()
    hits = [r for r in rows if r[key] == name]
    if len(hits) == 1:
        return hits[0], None
    if len(hits) > 1:
        return None, f"name '{name}' is ambiguous ({len(hits)} matches); use the integer id"
    tail = name.rsplit(".", 1)[-1].lower()
    near = [f"{r.get('id', rows.index(r))}={r[key]}" for r in rows if tail and tail in r[key].lower()][:5]
    return None, f"'{name}' is not a known {what} on this side" + (f"; similar: {near}" if near else "; use search_callables")


def ground(ctx, it, origin: str):
    """One proposal -> (Atom, None) or (None, error message for the agent)."""
    if not isinstance(it, dict):
        return None, "item is not an object"
    side = it.get("side") or "old"
    if side not in ("old", "new"):
        return None, f"side must be 'old' or 'new', not {side!r}"
    f = ctx.facts.get(side, {})
    is_repo, nargs = False, None
    if it.get("callable_id") is not None:
        rows = factsmod.callables(f.get("callables", []))
        c, err = _lookup(rows, "name", it["callable_id"], "callable_id")
        if err:
            return None, err
        name, is_repo, nargs = c["name"], c["origin"] == "repo", c["max_args"]
    elif it.get("call_id") is not None:
        calls = factsmod.external_calls(f.get("calls", []))
        rows = [{"id": i, **c} for i, c in enumerate(calls)]
        c, err = _lookup(rows, "api", it["call_id"], "call_id")
        if err:
            return None, err
        name, nargs = c["api"], max(c["args"]) + 1 if c["args"] else 0
    else:
        return None, "give call_id (list_external_calls) or callable_id (search_callables)"
    if not name or name.startswith("?."):
        return None, f"'{name}' has an unresolved name and cannot be modeled; pick another callable"
    role, arg = it.get("role"), it.get("arg")
    note = f"kind={it.get('kind', '')}; {str(it.get('why', ''))[:200]}"
    if role == "sink":
        hi = max(nargs or 0, 1)
        if not isinstance(arg, int) or isinstance(arg, bool) or arg < -1 or (nargs is not None and arg >= hi):
            return None, f"sink on {name}: arg must be an integer in -1..{hi - 1}, got {arg!r}"
        if is_repo:
            return Atom("snk", "callable_arg", {"callable": name, "arg": arg}, origin=origin, repo_specific=True, note=note), None
        return Atom("snk", "api_arg", {"api": name, "arg": arg}, origin=origin, note=note), None
    if role == "source":
        if is_repo:
            return Atom("src", "callable_return", {"callable": name}, origin=origin, repo_specific=True, note=note), None
        return Atom("src", "api_return", {"api": name, "arg": "ret"}, origin=origin, note=note), None
    if role == "source_param":
        if not isinstance(arg, int) or isinstance(arg, bool) or arg < 0:
            return None, f"source_param on {name}: arg must be a parameter index >= 0, got {arg!r}"
        return Atom("src", "param_of", {"callable": name, "arg": arg}, origin=origin, repo_specific=is_repo, note=note), None
    return None, f"role must be sink, source or source_param, not {role!r}"


def ground_all(ctx, items, origin: str) -> tuple[list, list]:
    atoms, errs = [], []
    for i, it in enumerate(items or []):
        a, err = ground(ctx, it, origin)
        if err:
            errs.append(f"atoms[{i}]: {err}")
        else:
            atoms.append(a)
    return atoms, errs


def _evidence_stats(summary: dict) -> dict:
    pairs = summary.get("pairs", [])
    return {"pairs_with_flow_old": sum(1 for p in pairs if p["alerts_old"]),
            "pairs_touching_old": sum(1 for p in pairs if p["touch_old"]),
            "pairs_surviving_new": sum(1 for p in pairs if p["touch_old"] and p["touch_new"])}


class LLMPolicy:
    name = "llm"

    def __init__(self, cfg: LLMConfig, case_dir: str, fallback, agent_steps: dict | None = None, roles: str = "all"):
        self.cfg, self.case_dir, self.fallback = cfg, case_dir, fallback
        self.agent_steps = agent_steps or {}
        self.roles = {"analyst", "modeler", "proposer"} if roles in ("all", "") else {r.strip() for r in roles.split(",")}
        self.log_path = os.path.join(case_dir, "agents.jsonl")

    # ------------------------------------------------------------ plumbing
    def _run(self, role: str, ctx, user: str, validate=None) -> dict | None:
        spec = ROLES[role]
        transcript: list = []
        t = time.time()
        rec = {"role": role, "model": self.cfg.model}
        try:
            out = run_agent(self.cfg, _prompt(spec["prompt"]), user, toolmod.schemas(spec["tools"]),
                            lambda n, a: toolmod.call(ctx, n, a) if n in spec["tools"] else {"error": "tool not allowed"},
                            max_steps=int(self.agent_steps.get(role, spec["max_steps"])), transcript=transcript,
                            output_schema=output_schema(spec["output"], ctx), validate=validate,
                            max_retries=int(spec.get("max_retries", self.cfg.max_retries)),
                            max_tool_chars=int(spec.get("max_tool_chars", 12000)))
            rec.update(answer=out["answer"], errors=out["errors"], usage=out["usage"], steps=out["steps"],
                       attempts=out["attempts"], feedback=out["feedback"])
            return out["answer"]
        except Exception as e:  # noqa: BLE001 - fall back to the deterministic generators
            rec["error"] = str(e)
            return None
        finally:
            rec["seconds"] = round(time.time() - t, 1)
            rec["transcript"] = transcript
            with open(self.log_path, "a") as f:
                f.write(json.dumps(rec, default=str) + "\n")

    def state(self) -> dict:
        return {"fallback": self.fallback.state()}

    def restore(self, st: dict) -> None:
        self.fallback.restore((st or {}).get("fallback", {}))

    # ------------------------------------------------------------ roles
    def analyse(self, ctx) -> dict:
        base = self.fallback.analyse(ctx)
        if "analyst" not in self.roles:
            return base
        sch = spacemod.schemas()

        def validate(ans):
            errs = [f"unknown bug class '{c}' (see list_bug_classes)" for c in ans.get("classes", []) if c not in sch]
            errs += [f"unknown source '{s}' (see list_vocabulary)" for s in ans.get("sources", []) if not ctx.ad.has_source(s)]
            errs += [f"unknown sink kind '{k}' (see list_vocabulary)" for k in ans.get("sink_kinds", []) if not ctx.ad.has_kind(k)]
            if not [c for c in ans.get("classes", []) if c in sch] and not [k for k in ans.get("sink_kinds", []) if ctx.ad.has_kind(k)]:
                errs.append("give at least one valid bug class or sink kind")
            return errs

        msg = {"task": "analyse", "cwe": ctx.case.cwe, "language": ctx.case.lang, **_safe_context(ctx, "analyst")}
        ans = self._run("analyst", ctx, json.dumps(msg, default=str), validate)
        if not ans:
            return base
        classes = [c for c in ans.get("classes", []) if c in sch]
        sources = [s for s in ans.get("sources", []) if ctx.ad.has_source(s)]
        kinds = [k for k in ans.get("sink_kinds", []) if ctx.ad.has_kind(k)]
        if not classes and not kinds:
            return base
        return {"classes": classes, "sink_kinds": kinds, "sources": sources or base["sources"],
                "library_mode": bool(ans.get("library_mode")), "rationale": str(ans.get("rationale", ""))[:600], "by": self.name}

    def model_calls(self, ctx) -> list:
        if "modeler" not in self.roles:
            return self.fallback.model_calls(ctx)
        kept: dict = {}  # valid atoms of every submission: a resubmission that drops a valid item does not lose it

        def validate(ans):
            atoms, errs = ground_all(ctx, ans.get("atoms", []), "llm:modeler")
            kept.update((a.id, a) for a in atoms)
            return errs

        msg = {"task": "model_calls", "bug_classes": ctx.classes, "library_mode": ctx.library_mode, **_safe_context(ctx, "modeler")}
        self._run("modeler", ctx, json.dumps(msg, default=str), validate)
        return self.fallback.model_calls(ctx) + list(kept.values())

    def propose(self, ctx, R, frontier, mode) -> list:
        """k diverse proposals for the open residuals (EXPLORE/DIVERSIFY) or around the incumbent (INTENSIFY)."""
        from ..model import Candidate

        if "proposer" not in self.roles:
            return []
        open_ids = {r.id for r in R}
        k = ctx.p.proposals_k
        built: dict = {}

        def to_candidate(i, pr):
            fam = pr.get("family")
            targets = [t for t in pr.get("targets", []) if t in open_ids]
            if not targets:
                return None, f"proposals[{i}]: targets must name open residuals {sorted(open_ids)}"
            if fam not in allowed_families(ctx):
                lvl = FAMILY_LEVEL.get(fam)
                why = f" (level {lvl} is not open yet; current level {ctx.level})" if lvl and lvl > ctx.level else ""
                return None, f"proposals[{i}]: family {fam!r} is not available{why}; choose one of {allowed_families(ctx)}"
            why = str(pr.get("why", ""))[:300]
            if fam == "atom":
                atoms, errs = ground_all(ctx, pr.get("atoms", []), "llm:proposer")
                if errs:
                    return None, "; ".join(f"proposals[{i}].{e}" for e in errs)
                new = [a for a in atoms if a.id not in ctx.space.atoms]
                if not new:
                    return None, f"proposals[{i}]: every atom is already in the space"
                return Candidate("atom", 1, new, targets, by="llm", why=why), None
            if fam == "class":
                cls = [c for c in pr.get("classes", []) if c in spacemod.schemas() and c not in ctx.classes]
                return (Candidate("class", 1, cls, targets, by="llm", why=why), None) if cls else \
                    (None, f"proposals[{i}]: no new valid bug class (current {ctx.classes})")
            if fam == "source":
                srcs = [s for s in pr.get("sources", []) if ctx.ad.has_source(s) and s not in ctx.sources_added]
                return (Candidate("source", 1, srcs, targets, by="llm", why=why), None) if srcs else \
                    (None, f"proposals[{i}]: no new threat model (already: {ctx.sources_added})")
            if fam == "library_mode":
                return Candidate("library_mode", 1, ["param_public"], targets, by="llm", why=why), None
            if fam == "T":
                return Candidate("T", 1, [ctx.next_T()], targets, by="llm", why=why), None
            if fam == "touch":
                return Candidate("touch", 3, ["arg"], targets, by="llm", why=why), None
            if fam == "form":
                name = str(pr.get("form_name") or "")
                if pr.get("form"):
                    name = name or f"llm_form_{len(ctx.forms.forms)}"
                    if name not in ctx.forms.forms:
                        errs = ctx.forms.admit(name, pr["form"], [ctx.ad])
                        if errs:
                            return None, f"proposals[{i}]: form rejected: " + "; ".join(errs)
                        ctx.forms.add(name, pr["form"], [ctx.ad])
                        ctx.note("form_admitted", name=name, form=pr["form"])
                if name not in ctx.forms.forms:
                    return None, f"proposals[{i}]: unknown form {name!r}; known: {sorted(ctx.forms.forms)}"
                inst = [a for a in ctx.forms.instances(name, ctx.facts, origin=f"llm:form:{name}") if a.id not in ctx.space.atoms]
                if not inst:
                    return None, f"proposals[{i}]: form {name} has no new instance in the facts of this case"
                lvl = ctx.forms.level(name)
                return Candidate("form", lvl, inst[:ctx.p.frontier_per_residual], targets, by="llm", why=why), None
            return None, f"proposals[{i}]: unknown family {fam!r}"

        def validate(ans):
            built.clear()
            errs, seen = [], set()
            props = ans.get("proposals", [])
            if not isinstance(props, list) or not props:
                return ["give at least one proposal (or the residuals cannot be addressed: say so in diagnosis and "
                        "propose the closest family)"]
            for i, pr in enumerate(props[: 2 * k]):
                c, err = to_candidate(i, pr if isinstance(pr, dict) else {})
                if err:
                    errs.append(err)
                    continue
                if c.key() in seen:
                    errs.append(f"proposals[{i}]: duplicate of an earlier proposal; proposals must be diverse")
                    continue
                seen.add(c.key())
                built[c.key()] = c
            return errs if not built else []  # partial success is accepted; the invalid ones are reported in the log

        msg = {"task": "propose", "mode": mode, "k": k, "level": ctx.level, "T": ctx.T, "T_levels": ctx.levels(),
               "T_meaning": {t: ctx.ad.LEVELS.get(t, "") for t in ctx.levels()}, "chi": ctx.chi,
               "bug_classes": ctx.classes, "library_mode": ctx.library_mode, "families": allowed_families(ctx),
               "budget_left": ctx.ledger.left(), "residuals": [r.to_dict() for r in R],
               "frontier_sample": [{"family": c.family, "adds": c.short(), "targets": c.targets, "rel": c.rel} for c in frontier[:15]],
               "family_stats": ctx.stats.to_dict(), "history": ctx.history[-6:],
               "incumbent": ctx.describe(ctx.incumbent)["text"] if ctx.incumbent else None,
               **_safe(lambda: {"incumbent_issues": _issues(ctx), "evidence": _evidence(ctx), "diff": _diff_view(ctx)})}
        ans = self._run("proposer", ctx, json.dumps(msg, default=str), validate)
        if not ans:
            return []
        validate(ans)
        return list(built.values())[: 2 * k]

    # kept for callers of the old private name
    def _atoms(self, ctx, items: list, origin: str) -> list:
        return ground_all(ctx, items, origin)[0]
