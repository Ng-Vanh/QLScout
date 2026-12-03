from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Optional

SLOTS = ("src", "snk", "bar")


@dataclass
class Case:
    cve: str
    lang: str  # "java" | "python"
    repo: str  # git URL
    fix_commits: list  # chronological; P+ = last commit
    buggy_commit: str = ""  # empty: parent of the first fix commit
    cwe: str = ""
    advisory: str = ""
    split: str = "dev"
    notes: str = ""

    @property
    def slug(self) -> str:
        parts = self.repo.rstrip("/").removesuffix(".git").split("/")
        return f"{parts[-2]}__{parts[-1]}"

    @classmethod
    def from_dict(cls, d: dict) -> "Case":
        keys = cls.__dataclass_fields__.keys()
        return cls(**{k: v for k, v in d.items() if k in keys})

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Atom:
    """One atom of the hypothesis space.

    slot: src | snk | bar
    form: src: threat | mad | api_return | param_public | param_of
          snk: kind | api_arg
          bar: check | config | transform
    params: form parameters (language neutral; the adapter renders them to QL)
    origin: knowledge:<id> | fact:<id> | llm:<agent> | relax:<atom id>
    repo_specific: True if it names a repo-internal entity (allowed only in RepoModel, penalized)
    """

    slot: str
    form: str
    params: dict
    origin: str = ""
    repo_specific: bool = False
    note: str = ""

    @property
    def id(self) -> str:
        return f"{self.slot}:{self.form}:" + json.dumps(self.params, sort_keys=True, separators=(",", ":"))

    def short(self) -> str:
        p = self.params
        if self.form == "check":
            s = f"check[{p['mode']}]{{{','.join(p['ops'])}}}"
            if p.get("consts"):
                s += f"+consts{p['consts']}"
            if p.get("branch") is not None:
                s += f"@{str(p['branch']).lower()}"
            return s
        if self.form == "any":
            return " | ".join(Atom("bar", x["form"], x["params"]).short() for x in p["parts"])
        if self.form in ("config", "transform"):
            return f"{self.form}:{p.get('op')}"
        if self.form in ("threat", "kind", "mad"):
            return f"{self.form}:{p.get('name')}"
        if self.form in ("api_arg", "api_return"):
            return f"{self.form}:{p.get('api')}" + (f"#{p.get('arg')}" if "arg" in p else "")
        if self.form in ("callable_arg", "callable_return", "param_of"):
            return f"{self.form}:{p.get('callable')}" + (f"#{p.get('arg')}" if p.get("arg") is not None else "")
        return f"{self.form}:{json.dumps(p, sort_keys=True)}"

    def generality(self) -> int:
        """Generality score used by the objective (higher = more general). Does not affect soundness."""
        if self.repo_specific:
            return 0
        if self.slot == "bar":
            p = self.params
            if self.form == "any":  # composite: less general than each part
                return min(Atom("bar", x["form"], x["params"]).generality() for x in p["parts"]) - 20
            return 100 - 10 * len(p.get("ops", [])) - 5 * len(p.get("consts", []))
        return {"threat": 3, "kind": 3, "mad": 3, "param_public": 2, "api_return": 1, "api_arg": 1}.get(self.form, 0)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["id"] = self.id
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Atom":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class Hypothesis:
    S: tuple
    K: tuple
    T: str
    b: Optional[str]  # barrier atom id or None

    def key(self) -> str:
        return json.dumps([sorted(self.S), sorted(self.K), self.T, self.b])


@dataclass
class Space:
    """L3: atoms per slot. Append-only (rejections are recorded in beliefs)."""

    atoms: dict = field(default_factory=dict)  # id -> Atom

    def add(self, a: Atom) -> bool:
        if a.id in self.atoms:
            return False
        self.atoms[a.id] = a
        return True

    def slot(self, s: str) -> list:
        return [a for a in self.atoms.values() if a.slot == s]

    def to_json(self) -> list:
        return [a.to_dict() for a in self.atoms.values()]

    @classmethod
    def from_json(cls, rows: list) -> "Space":
        sp = cls()
        for r in rows:
            sp.add(Atom.from_dict(r))
        return sp


@dataclass
class Residual:
    """What the evidence leaves unexplained. `size` measures progress."""

    id: str  # stable across iterations, e.g. "R3:threat:remote|kind:path-injection"
    kind: str  # R2 | R2f | R3 | R5 | RS1 | RV | Rq
    where: dict = field(default_factory=dict)
    size: int = 1

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Candidate:
    """One expansion proposed by any generator (rules, frontier, LLM, grammar). rel and cost are set by the system."""

    family: str  # class | source | library_mode | atom | form | T | touch
    level: int  # 1 instances, 2 forms, 3 structure (T, touch)
    adds: list = field(default_factory=list)  # Atoms; for class/source: names; for T/touch: [value]
    targets: list = field(default_factory=list)  # residual ids
    by: str = ""  # rules | frontier | llm | grammar
    rel: float = 0.0
    cost: float = 0.0
    radius: int = 0
    why: str = ""
    form: dict | None = None  # definition of a new form (family "form" proposed by an agent)

    def key(self) -> str:
        items = [a.id if isinstance(a, Atom) else str(a) for a in self.adds]
        return json.dumps([self.family, sorted(items)])

    def short(self) -> str:
        items = [a.short() if isinstance(a, Atom) else str(a) for a in self.adds]
        return f"{self.family}:{','.join(items[:4])}{'…' if len(items) > 4 else ''}"
