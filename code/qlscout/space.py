from __future__ import annotations

import json
import os
from typing import Iterable

from . import config
from .lang.base import Adapter
from .model import Atom, Space



def schemas() -> dict:
    return json.load(open(os.path.join(config.KNOWLEDGE, "schemas.json")))["classes"]


def classes_for_cwe(cwe: str) -> list[str]:
    return [k for k, v in schemas().items() if cwe in v["cwes"]]


def source_atoms(ad: Adapter, names: Iterable[str], library_mode: bool, origin: str) -> list[Atom]:
    out = [Atom("src", "threat", {"name": n}, origin=origin) for n in dict.fromkeys(names) if ad.has_source(n)]
    if library_mode:
        out.append(Atom("src", "param_public", {}, origin=origin + ":library"))
    return out


def sink_atoms(ad: Adapter, kinds: Iterable[str], origin: str) -> list[Atom]:
    return [Atom("snk", "kind", {"name": k}, origin=origin) for k in dict.fromkeys(kinds) if ad.has_kind(k)]


def class_atoms(ad: Adapter, classes: list[str], library_mode: bool) -> tuple[list[Atom], list[Atom]]:
    sch = schemas()
    srcs, snks = [], []
    for c in classes:
        if c not in sch:
            continue
        srcs += source_atoms(ad, sch[c]["sources"], library_mode, f"knowledge:{c}")
        snks += sink_atoms(ad, sch[c]["sink_kinds"], f"knowledge:{c}")
    return srcs, snks


CMP_PREFIX = "__cmp_"  # comparison pseudo-operations (Path 1)


def barrier_atoms(sites: list[dict], added_ops: Iterable[str] = (), max_ops: int = 10, max_consts: int = 3,
                  cmp_ops: bool = True) -> list[Atom]:
    """Most specific barrier atoms for every check site the patch adds: one per (site, variable) op-set.

    The variable itself is not part of the atom: an atom matches ANY check with these operations.
    Condition sites get both branches; the oracle decides which one is safe.
    """
    out: dict = {}
    for s in sites:
        consts = s["consts"][:max_consts]
        for var, ops in s["ops_by_var"].items():
            ops = sorted(o for o in ops if cmp_ops or not o.startswith(CMP_PREFIX))[:max_ops]
            if not ops:
                continue
            branches = [True, False] if s["mode"] == "cond" else [None]
            for br in branches:
                a = Atom("bar", "check", {"mode": s["mode"], "ops": ops, "consts": consts, "branch": br},
                         origin=f"fact:{s['site']}", note=f"var={var} in {s['callable']}")
                out.setdefault(a.id, a)
    for op in added_ops:
        for form in ("transform", "config"):
            a = Atom("bar", form, {"op": op}, origin="fact:added-call")
            out.setdefault(a.id, a)
    return list(out.values())


def relax_neighbors(a: Atom) -> list[Atom]:
    """Single-step generalizations of a check atom: drop one op or one constant (Proposition 3)."""
    if a.form != "check":
        return []
    p = a.params
    out = []
    for i in range(len(p["ops"])):
        if len(p["ops"]) > 1:
            out.append(Atom("bar", "check", {**p, "ops": p["ops"][:i] + p["ops"][i + 1:]}, origin=f"relax:{a.id}", note=a.note))
    for i in range(len(p.get("consts") or [])):
        out.append(Atom("bar", "check", {**p, "consts": p["consts"][:i] + p["consts"][i + 1:]}, origin=f"relax:{a.id}", note=a.note))
    return out


def learned_path(lang: str) -> str:
    return os.path.join(config.KNOWLEDGE, "learned", f"{lang}.json")


def learned_atoms(ad: Adapter, classes: list[str]) -> list[Atom]:
    """API atoms promoted by the Librarian from accepted dev-set solutions (K2 extension, with provenance)."""
    path = learned_path(ad.name)
    if not os.path.isfile(path):
        return []
    out = []
    for e in json.load(open(path)).get("atoms", []):
        if not classes or set(e.get("classes", [])) & set(classes):
            out.append(Atom(e["slot"], e["form"], e["params"], origin=f"learned:{e.get('from', '')}", note=e.get("note", "")))
    return out


def save(space: Space, cve: str) -> None:
    json.dump(space.to_json(), open(os.path.join(config.run_dir(cve), "space.json"), "w"), indent=1)
