from __future__ import annotations

import json
import os
from typing import Iterable

from .. import config
from ..model import Atom


def qs(s: str) -> str:
    """QL string literal."""
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t") + '"'


def qset(xs: Iterable[str]) -> str:
    xs = list(xs)
    return qs(xs[0]) if len(xs) == 1 else "[" + ", ".join(qs(x) for x in xs) + "]"


class Adapter:
    name = ""
    LIB = ""
    FLOW = "DataFlow"  # DataFlow (taint steps added explicitly, no default sanitizers) or TaintTracking
    FACT_QUERIES: dict = {}

    def __init__(self):
        self.vocab = json.load(open(os.path.join(config.KNOWLEDGE, "lang", f"{self.name}.json")))

    # ------------------------------------------------------------ basics
    @property
    def codeql_language(self) -> str:
        return self.vocab["codeql_language"]

    @property
    def pack(self) -> str:
        return self.vocab["pack"]

    def is_source_file(self, path: str) -> bool:
        return path.endswith(tuple(self.vocab["source_exts"]))

    def is_test_path(self, path: str) -> bool:
        p = "/" + path
        base = os.path.basename(path)
        for m in self.vocab["test_path_markers"]:
            if m.startswith("/") and m in p:
                return True
            if not m.startswith("/") and (base.startswith(m) or base.endswith(m)):
                return True
        return False

    def header(self) -> str:
        return "\n".join(f"import {i}" for i in self.vocab["imports"]) + "\nimport Delta\n"

    def test_file_pred(self) -> str:
        """qsTestFile(File f): path-based, same markers as the Python-side filter."""
        conds = []
        for m in self.vocab["test_path_markers"]:
            if m.startswith("/"):
                conds.append(f'("/" + f.getRelativePath()).matches({qs("%" + m + "%")})')
            else:
                conds.append(f"(f.getBaseName().matches({qs(m + '%')}) or f.getBaseName().matches({qs('%' + m)}))")
        return "predicate qsTestFile(File f) {\n  " + " or\n  ".join(conds) + "\n}\n"

    LIB_DELTA = ""

    def lib(self, delta: bool = True) -> str:
        text = self.test_file_pred() + self.LIB.replace("@@ASSERT_LIKE@@", qset(self.vocab["assert_like"] or ["__none__"]))
        return text + (self.LIB_DELTA if delta else "")

    # ------------------------------------------------------------ atoms
    def has_kind(self, kind: str) -> bool:
        return kind in self.vocab["sinks"] or any(e["kind"] == kind for e in self.vocab.get("extra_sinks", []))

    def has_source(self, name: str) -> bool:
        return name in self.vocab["sources"]

    def api_body(self, api: str, arg) -> str:  # pragma: no cover - implemented per language
        raise NotImplementedError

    def atom_body(self, a: Atom) -> str:
        from .forms import registry

        reg = getattr(self, "registry", None) or registry()  # the case's registry (agent forms included)
        if reg.handles(a.form):
            return reg.render(a)
        p = a.params
        if a.slot == "src":
            if a.form == "threat":
                return self.vocab["sources"][p["name"]]
            if a.form == "mad":
                return f"sourceNode(n, {qs(p['name'])})"
            if a.form == "param_public":
                return self.vocab["param_public"]
            if a.form in ("api_return", "api_arg"):
                return self.api_body(p["api"], p.get("arg", "ret"))
            if a.form == "param_of":
                return self.param_of_body(p["callable"], p.get("arg"))
            if a.form == "callable_return":
                return self.callable_body(p["callable"], "ret")
        if a.slot == "snk":
            if a.form == "kind":
                parts = []
                if p["name"] in self.vocab["sinks"]:
                    parts.append(self.vocab["sinks"][p["name"]])
                for e in self.vocab.get("extra_sinks", []):
                    if e["kind"] == p["name"]:
                        parts.append(self.api_body(e["api"], e["arg"]))
                return " or ".join(f"({x})" for x in parts) or "none()"
            if a.form == "api_arg":
                return self.api_body(p["api"], p["arg"])
            if a.form == "callable_arg":
                return self.callable_body(p["callable"], p["arg"])
        if a.slot == "bar":
            return self.barrier_body(a)
        raise ValueError(f"cannot render atom: {a.id}")

    # ------------------------------------------------------------ hypothesis language Theta
    #: primitives of knowledge/forms.json that this adapter's QL library defines (C6)
    PRIMITIVE_PREDICATES = {"callTo", "callUnder", "atModuleLevel", "argOf", "operandOf", "retOf", "guardedBy",
                            "whenExists", "fieldCallArg", "fieldWrittenIn", "fieldReadFromParam"}
    #: propagation levels with their meaning (shown to agents); every level must differ from the one below
    LEVELS = {"T0": "default taint steps of the language library",
              "T1": "T0 + implicit reads of fields/containers at sinks (and the language's T1 step)",
              "T2": "T1 + propagation through calls of unmodeled library functions (operand -> result)"}
    #: touch relations, narrowest first: node ⊆ arg
    TOUCH = {"node": "a path node lies inside a changed callable",
             "arg": "node, or a path node is an argument of a call to a changed callable"}

    def param_of_body(self, callable_name: str, arg) -> str:  # pragma: no cover
        raise NotImplementedError

    def callable_body(self, name: str, arg) -> str:  # pragma: no cover
        raise NotImplementedError

    def barrier_body(self, a: Atom) -> str:
        p = a.params
        if a.form == "check":
            ops = p.get("ops") or []
            consts = p.get("consts") or []
            conds = [f'siteMode(s, {qs(p["mode"])})']
            if ops:
                conds.append(f"forall(string o | o = {qset(ops)} | siteOp(s, v, o))")
            else:
                conds.append("siteOp(s, v, _)")
            if consts:
                conds.append(f"forall(string k | k = {qset(consts)} | siteConst(s, k))")
            if p["mode"] == "cond":
                conds.append(f"qsCondBarrier(s, v, n, {str(bool(p['branch'])).lower()})")
            else:
                conds.append("qsCallBarrier(s, v, n)")
            return f"exists({self.SITE_T} s, {self.VAR_T} v | " + " and ".join(conds) + ")"
        if a.form == "any":  # composite barrier (Path 1): a node blocked by any part
            parts = [self.barrier_body(Atom("bar", x["form"], x["params"])) for x in p["parts"]]
            return " or ".join(f"({x})" for x in parts)
        if a.form == "transform":
            return f"qsTransform(n, {qs(p['op'])})"
        if a.form == "config":
            return f"qsConfigured(n, {qs(p['op'])})"
        raise ValueError(a.id)

    SITE_T = "Expr"
    VAR_T = "Variable"

    # ------------------------------------------------------------ query
    def atoms_qll(self, srcs: list[Atom], snks: list[Atom]) -> str:
        def pred(name: str, atoms: list[Atom]) -> str:
            if not atoms:
                return f"predicate {name}(DataFlow::Node n, string id) {{ none() }}\n"
            body = "\n  or\n".join(f"  id = {qs(a.id)} and ({self.atom_body(a)})" for a in atoms)
            return f"predicate {name}(DataFlow::Node n, string id) {{\n{body}\n}}\n"

        return pred("srcAtom", srcs) + "\n" + pred("sinkAtom", snks)

    def steps(self, T: str) -> str:
        return self.vocab["steps"][T]

    def config_module(self, name: str, T: str, barrier: str | None, src: str = "srcAtom(n, _)",
                      snk: str = "sinkAtom(n, _)") -> str:
        # K7: sources and sinks in test code are not reported
        lines = [f"module {name} implements DataFlow::ConfigSig {{",
                 f"  predicate isSource(DataFlow::Node n) {{ ({src}) and not qsTestFile(n.getLocation().getFile()) }}",
                 f"  predicate isSink(DataFlow::Node n) {{ ({snk}) and not qsTestFile(n.getLocation().getFile()) }}"]
        if barrier:
            lines.append(f"  predicate isBarrier(DataFlow::Node n) {{ {barrier} }}")
        step = self.steps(T)
        if step and not (self.FLOW == "TaintTracking" and T == "T0"):
            lines.append(f"  predicate isAdditionalFlowStep(DataFlow::Node a, DataFlow::Node b) {{ {step} }}")
        if T in ("T1", "T2"):
            lines.append(f"  predicate allowImplicitRead(DataFlow::Node n, DataFlow::ContentSet c) {{ isSink(n) and exists(c) }}")
        lines.append("}")
        return "\n".join(lines)

    def evidence_query(self, T: str, barriers: list[Atom], atoms_text: str, with_none: bool = True) -> str:
        """Evidence query: one dataflow configuration per barrier.

        Selects (bid, sid, kid, srcLoc, sinkLoc, touch, touchArg, units): touch = some path node is in dV (chi node);
        touchArg = touch, or some path node is an argument of a call to a dV callable (chi arg); units = the dV
        callables the path traverses (comma separated), for the residual R2.
        """
        mods, rows = [], []
        cfgs = ([("none", None)] if with_none else []) + [(a.id, self.atom_body(a)) for a in barriers]
        for i, (bid, body) in enumerate(cfgs):
            mods.append(self.config_module(f"Cfg{i}", T, body))
            mods.append(f"module F{i} = {self.FLOW}::Global<Cfg{i}>;")
            rows.append(f"""  b = {qs(bid)} and exists(F{i}::PathNode ps, F{i}::PathNode pt | F{i}::flowPath(ps, pt) and s = ps.getNode() and t = pt.getNode() and
    (if exists(F{i}::PathNode m | ps.getASuccessor*() = m and m.getASuccessor*() = pt and inDelta(m.getNode())) then touch = true else touch = false) and
    (if exists(F{i}::PathNode m | ps.getASuccessor*() = m and m.getASuccessor*() = pt and inDeltaArg(m.getNode())) then targ = true else targ = false) and
    units = concat(string u | exists(F{i}::PathNode m | ps.getASuccessor*() = m and m.getASuccessor*() = pt and u = qsDeltaUnit(m.getNode())) | u, ","))""")
        return (self.header() + "\n" + self.lib() + "\n" + atoms_text + "\n" + "\n".join(mods) + "\n\n" + self.LOC +
                "\npredicate row(string b, DataFlow::Node s, DataFlow::Node t, boolean touch, boolean targ, string units) {\n" +
                "\n  or\n".join(rows) +
                "\n}\n\nfrom string b, DataFlow::Node s, DataFlow::Node t, boolean touch, boolean targ, string units, string sid, string kid\n"
                "where row(b, s, t, touch, targ, units) and srcAtom(s, sid) and sinkAtom(t, kid)\n"
                "select b, sid, kid, qsLoc(s), qsLoc(t), touch, targ, units\n")

    def stats_query(self, atoms_text: str) -> str:
        return (self.header() + "\n" + self.lib() + "\n" + atoms_text + "\n" +
                "from string role, string id, int c\n"
                "where role = \"src\" and srcAtom(_, id) and c = count(DataFlow::Node n | srcAtom(n, id))\n"
                "   or role = \"snk\" and sinkAtom(_, id) and c = count(DataFlow::Node n | sinkAtom(n, id))\n"
                "select role, id, c\n")

    SINK_APIS = ""

    def sink_apis_query(self, atoms_text: str) -> str:
        """(sink atom id, API name, argument index, node location) for every sink node that is a call operand."""
        return self.header() + "\n" + self.lib() + "\n" + atoms_text + "\n" + self.SINK_APIS

    FACTS_LIB = ""  # scoped helpers used only by fact queries (PF-1a)

    def fact_query(self, name: str) -> str:
        return self.header() + "\n" + self.lib() + "\n" + self.FACTS_LIB + "\n" + self.FACT_QUERIES[name]

    LOC = ""

    def final_query(self, cve: str, srcs: list[Atom], snks: list[Atom], bar: Atom | None, T: str) -> dict:
        """Final path-problem query: Spec.qll holds public atoms only; RepoModel.qll holds repo-specific atoms."""
        pub_s = [a for a in srcs if not a.repo_specific]
        pub_k = [a for a in snks if not a.repo_specific]
        rep_s = [a for a in srcs if a.repo_specific]
        rep_k = [a for a in snks if a.repo_specific]

        def disj(atoms):
            return " or\n  ".join(f"({self.atom_body(a)})" for a in atoms) or "none()"

        qslib = "/** qlscout helper library (no dependency on the analysed repo). */\n" + self.header().replace("import Delta\n", "") + "\n" + self.lib_final()
        spec = (f"/** Specification generated by qlscout for {cve}. Public API only. */\nimport QsLib\n" +
                "import RepoModel\n" +
                f"\npredicate specSource(DataFlow::Node n) {{\n  {disj(pub_s)}\n  or repoSource(n)\n}}\n"
                f"\npredicate specSink(DataFlow::Node n) {{\n  {disj(pub_k)}\n  or repoSink(n)\n}}\n"
                f"\npredicate specBarrier(DataFlow::Node n) {{\n  {self.atom_body(bar) if bar else 'none()'}\n}}\n")
        repo = (f"/** Repo-specific atoms (penalized by the objective). */\nimport QsLib\n" +
                f"\npredicate repoSource(DataFlow::Node n) {{\n  {disj(rep_s)}\n}}\n"
                f"\npredicate repoSink(DataFlow::Node n) {{\n  {disj(rep_k)}\n}}\n")
        cfg = self.config_module("QsCfg", T, "specBarrier(n) and barrierEnabled()", "specSource(n)", "specSink(n)")
        query = (f"/**\n * @name qlscout {cve}\n * @kind path-problem\n * @problem.severity error\n * @id qlscout/{cve.lower()}\n */\n\n" +
                 self.header().replace("import Delta\n", "") + "import Spec\nimport Switches\n\n" + cfg +
                 f"\n\nmodule QsFlow = {self.FLOW}::Global<QsCfg>;\n\nimport QsFlow::PathGraph\n\n"
                 "from QsFlow::PathNode source, QsFlow::PathNode sink\nwhere QsFlow::flowPath(source, sink)\n"
                 "select sink.getNode(), source, sink, \"Data from $@ reaches a dangerous operation.\", source.getNode(), \"source\"\n")
        switches = "/** H4 counterfactual: replace any() with none() to disable the barrier. */\npredicate barrierEnabled() { any() }\n"
        return {"Query.ql": query, "Spec.qll": spec, "RepoModel.qll": repo, "Switches.qll": switches, "QsLib.qll": qslib}

    def lib_final(self) -> str:
        """Library for the final query: no dependency on Delta, so it runs on other repos."""
        return self.lib(delta=False)
