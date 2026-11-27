from __future__ import annotations

import json
import os
from itertools import product

from .. import config
from ..model import Atom
from .base import qs

SCALARS = ("string", "int")


def _load() -> dict:
    return json.load(open(os.path.join(config.KNOWLEDGE, "forms.json")))


class FormError(ValueError):
    pass


class FormRegistry:
    def __init__(self, data: dict | None = None):
        d = data or _load()
        self.primitives: dict = d["primitives"]
        self.combinators: list = d.get("combinators", ["union", "inter"])
        self.builtin: dict = d.get("builtin", {})
        self.forms: dict = {}
        self.rejected: dict = {}
        for name, f in d.get("forms", {}).items():
            errs = self.admit(name, f)
            if errs:
                self.rejected[name] = errs
            else:
                self.forms[name] = f

    # ------------------------------------------------------------ admission (C1-C6)
    def admit(self, name: str, f: dict, adapters: list | None = None) -> list[str]:
        """Errors of a form definition; empty list = admissible."""
        errs = []
        if name in self.builtin:
            errs.append(f"{name}: name of a built-in form")
        if f.get("slot") not in ("src", "snk", "bar"):
            errs.append(f"{name}: slot must be src, snk or bar")
        if not isinstance(f.get("level"), int) or f["level"] < 2:
            errs.append(f"{name}: level must be an integer >= 2 (level 1 is the built-in vocabulary)")
        params = f.get("params") or {}
        if any(t not in SCALARS for t in params.values()):
            errs.append(f"{name}: parameter types must be in {SCALARS} (C4: canonical ids)")
        # C3: order
        if "order" not in f:
            errs.append(f"{name}: missing order (C3)")
        # C2 (monotone primitives only) + types
        used: set = set()
        try:
            t = self._type(f.get("def"), params, used)
            if t != "Node":
                errs.append(f"{name}: def must denote a node set, not {t}")
        except FormError as e:
            errs.append(f"{name}: {e}")
        # C1: every parameter is used and grounded
        g = f.get("ground") or {}
        grounded = set((g.get("bind") or {})) | set((g.get("enum") or {})) | set((g.get("derive") or {}))
        for p in params:
            if p not in used:
                errs.append(f"{name}: parameter {p} is not used by def")
            if p not in grounded:
                errs.append(f"{name}: parameter {p} is not grounded in facts (C1)")
        if not g.get("table"):
            errs.append(f"{name}: ground.table is required (C1)")
        # C5: repo parameters are declared
        if any(p not in params for p in f.get("repo_params", [])):
            errs.append(f"{name}: repo_params must name parameters (C5)")
        # C6: every adapter renders every primitive used (templates are shared; adapters declare predicates)
        for ad in adapters or []:
            missing = [p for p in self._prims(f.get("def")) if p not in getattr(ad, "PRIMITIVE_PREDICATES", {})]
            if missing:
                errs.append(f"{name}: adapter {ad.name} lacks primitives {missing} (C6)")
        return errs

    def _prims(self, tree) -> set:
        if isinstance(tree, list) and tree:
            out = {tree[0]} if tree[0] in self.primitives else set()
            for x in tree[1:]:
                out |= self._prims(x)
            return out
        return set()

    def _type(self, tree, params: dict, used: set) -> str:
        if isinstance(tree, str) and tree.startswith("$"):
            p = tree[1:]
            if p not in params:
                raise FormError(f"unknown parameter {tree}")
            used.add(p)
            return params[p]
        if isinstance(tree, bool):
            raise FormError("boolean literals are not allowed; use a string parameter")
        if isinstance(tree, int):
            return "int"
        if isinstance(tree, str):
            return "string"
        if not isinstance(tree, list) or not tree:
            raise FormError(f"malformed derivation {tree!r}")
        head, args = tree[0], tree[1:]
        if head in ("not", "forall", "neg"):
            raise FormError(f"'{head}' is not monotone (C2)")
        if head in self.combinators:
            if len(args) < 2:
                raise FormError(f"{head} needs at least two operands")
            ts = [self._type(a, params, used) for a in args]
            if head == "union" and set(ts) != {"Node"}:
                raise FormError("union combines node sets only")
            if head == "inter" and "Node" not in ts:
                raise FormError("inter needs at least one node set")
            if any(x not in ("Node", "Cond") for x in ts):
                raise FormError(f"{head} operands must be node sets or conditions")
            return "Node"
        prim = self.primitives.get(head)
        if prim is None:
            raise FormError(f"unknown primitive {head} (C2: only declared monotone primitives)")
        if len(args) != len(prim["args"]):
            raise FormError(f"{head} takes {len(prim['args'])} arguments")
        for want, a in zip(prim["args"], args):
            got = self._type(a, params, used)
            if want != got:
                raise FormError(f"{head}: expected {want}, got {got}")
        return prim["type"]

    # ------------------------------------------------------------ rendering
    def handles(self, form: str) -> bool:
        return form in self.forms

    def level(self, form: str) -> int:
        if form in self.forms:
            return self.forms[form]["level"]
        return self.builtin.get(form, {}).get("level", 1)

    def render(self, a: Atom) -> str:
        f = self.forms[a.form]
        counter = [0]
        return self._ql(f["def"], "n", a.params, counter)

    def _lit(self, tree, params: dict):
        if isinstance(tree, str) and tree.startswith("$"):
            v = params[tree[1:]]
        else:
            v = tree
        return str(int(v)) if isinstance(v, int) and not isinstance(v, bool) else qs(str(v))

    def _ql(self, tree, out: str, params: dict, counter: list) -> str:
        head, args = tree[0], tree[1:]
        if head in ("union", "inter"):
            op = " or " if head == "union" else " and "
            return "(" + op.join(f"({self._ql(a, out, params, counter)})" for a in args) + ")"
        prim = self.primitives[head]
        if prim.get("filter"):  # Call -> Call restriction on the same variable
            return f"({self._ql(args[0], out, params, counter)}) and {prim['ql'].format(out=out)}"
        binds, conds, vals = [], [], []
        for want, a in zip(prim["args"], args):
            if want == "Call":
                counter[0] += 1
                v = f"qc{counter[0]}"
                binds.append(f"QsCall {v}")
                conds.append(self._ql(a, v, params, counter))
                vals.append(v)
            else:
                vals.append(self._lit(a, params))
        expr = prim["ql"].format(*vals, out=out)
        if not binds:
            return expr
        return f"exists({', '.join(binds)} | " + " and ".join(conds + [expr]) + ")"

    # ------------------------------------------------------------ grounding and order
    def instances(self, form: str, facts: dict, origin: str) -> list[Atom]:
        """Every instance of a form whose parameters are bound by rows of a fact table (C1)."""
        f = self.forms[form]
        g = f["ground"]
        sides = ("old", "new") if g.get("side", "both") == "both" else (g["side"],)
        enum = g.get("enum") or {}
        out: dict = {}
        for side in sides:
            for row in facts.get(side, {}).get(g["table"], []) or []:
                base = {}
                for p, col in (g.get("bind") or {}).items():
                    v = row[col]
                    base[p] = int(v) if f["params"][p] == "int" else str(v)
                for p, (fn, src) in (g.get("derive") or {}).items():
                    base[p] = _derive(fn, base[src])
                if any(v in ("", None) for v in base.values()):
                    continue
                keys = list(enum)
                for combo in product(*(enum[k] for k in keys)) if keys else [()]:
                    params = {**base, **dict(zip(keys, combo))}
                    a = Atom(f["slot"], form, params, origin=origin,
                             repo_specific=any(p in f.get("repo_params", []) for p in params))
                    out.setdefault(a.id, a)
        return list(out.values())

    def neighbors(self, a: Atom):
        """Generalization neighbors from the registry; None = not a registry form (caller falls back)."""
        if a.form in self.forms:
            return []  # order "none": every instance is its own minimal element
        return None

    def for_residual(self, kind: str, level: int) -> list[str]:
        return [n for n, f in self.forms.items() if f["level"] <= level and kind in f.get("residuals", [])]

    def add(self, name: str, f: dict, adapters: list | None = None) -> list[str]:
        """Admit a new (e.g. agent-proposed) form at run time. Returns the errors; empty = added."""
        errs = self.admit(name, f, adapters)
        if not errs:
            self.forms[name] = f
        return errs


def _derive(fn: str, v: str) -> str:
    if fn == "first_segment":
        return str(v).split(".", 1)[0]
    raise FormError(f"unknown derive function {fn}")


_REG: FormRegistry | None = None


def registry() -> FormRegistry:
    global _REG
    if _REG is None:
        _REG = FormRegistry()
    return _REG
