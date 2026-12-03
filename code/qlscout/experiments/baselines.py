from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import subprocess
import time

from .. import config
from ..model import Case
from . import sarif as S

log = logging.getLogger(__name__)

REPOS = {  # pinned at the commit inspected when this module was written (2026-11-23)
    "qlcoder": ("https://github.com/neuralprogram/qlcoder", "b879ac2c90aac7fcc0b2e73caf117c2a12bf20e9"),
    "iris": ("https://github.com/iris-sast/iris", "d2059f299a80a68ea4a0b0315eec2f42b8743776"),
    "cwe-bench-java": ("https://github.com/iris-sast/cwe-bench-java", "afe0ebd0adc237abb46255f9cd479b1d71819136"),
}

REGISTRY = {
    "B1": {"kind": "runner", "name": "CodeQL security-extended", "fn": "run_b1", "llm": False,
           "note": "suite on P- and P+; scored on the alerts of rules tagged with the case CWE (as QLCoder's CodeQL "
                   "baseline) and on all alerts (b1_all)"},
    "B2": {"kind": "published", "name": "IRIS", "method": "IRIS", "repo": "iris",
           "note": "P on 119 test CVEs (vulnerable version only); R needs the IRIS pipeline with our LLM"},
    "B3": {"kind": "published", "name": "QLCoder", "method": "QLCoder", "repo": "qlcoder",
           "note": "P on 161 test CVEs, oracle in the loop; R needs Claude Code + MCP (Docker)"},
    "B3b": {"kind": "published", "name": "Claude Code (no QLCoder)", "method": "ClaudeCode", "repo": "qlcoder"},
    "B4": {"kind": "runner", "name": "plain LLM agent with CodeQL", "fn": "run_agent_ql", "mode": "b4", "llm": True},
    "B5": {"kind": "runner", "name": "patch signature (MVP/Patch2QL approximation)", "fn": "run_b5", "llm": False},
    "B6": {"kind": "config", "name": "minimal RGX",
           "set": ["level_max=1", "proposals_k=1", "max_batch=1", "use_frontier=false", "use_hard_prune=false",
                   "descend=false", "descend_exact=false"]},
    "B7": {"kind": "config", "name": "blind generator (3 seeds)", "set": ["scheduler=random"], "seeds": [1, 2, 3]},
    "B8": {"kind": "config", "name": "exhaustive level I", "no_llm": True,
           "set": ["budget=1000", "iterations=100", "radius_max=2", "max_batch=50"]},
    "B9": {"kind": "runner", "name": "one-shot LLM query", "fn": "run_agent_ql", "mode": "b9", "llm": True},
    "B10": {"kind": "runner", "name": "LLM-written QL + RGX diff checks", "fn": "run_agent_ql", "mode": "b10", "llm": True},
    "B11": {"kind": "config", "name": "one-shot specification + RGX exploit", "set": ["iterations=1", "improve_rounds=0"]},
    "B12": {"kind": "runner", "name": "QLScout + agent fallback with refusal certificate", "fn": "run_hybrid",
            "with_cert": True, "llm": True},
    "B12b": {"kind": "runner", "name": "QLScout + agent fallback without certificate", "fn": "run_hybrid",
             "with_cert": False, "llm": True},
}


def fetch(names: list[str] | None = None, root: str | None = None) -> dict:
    """Clone the baseline repositories at their pinned commits into work/baselines/<name>."""
    root = root or os.path.join(config.ROOT, "work", "baselines")
    os.makedirs(root, exist_ok=True)
    out = {}
    for name, (url, sha) in REPOS.items():
        if names and name not in names:
            continue
        d = os.path.join(root, name)
        if not os.path.isdir(os.path.join(d, ".git")):
            subprocess.run(["git", "clone", "--filter=blob:none", url, d], check=True, capture_output=True)
        subprocess.run(["git", "-C", d, "fetch", "--quiet", "origin", sha], capture_output=True)
        subprocess.run(["git", "-C", d, "checkout", "--quiet", sha], check=True, capture_output=True)
        out[name] = {"path": d, "commit": sha}
    json.dump(out, open(os.path.join(root, "pins.json"), "w"), indent=1)
    return out


def _rdir(case: Case, run: str) -> str:
    d = os.path.join(config.case_dir(case.cve), "runs", run)
    os.makedirs(d, exist_ok=True)
    return d


def _save(rdir: str, result: dict) -> dict:
    with open(os.path.join(rdir, "result.json"), "w") as f:
        json.dump(result, f, indent=2, default=str)
    return result


def _read(path: str) -> str:
    with open(path, errors="replace") as f:
        return f.read()


def _pack(qdir: str, case: Case, text: str, name: str) -> str:
    from ..lang import get as get_adapter

    os.makedirs(qdir, exist_ok=True)
    for f in os.listdir(qdir):
        if f.endswith((".ql", ".qll")):
            os.remove(os.path.join(qdir, f))
    ad = get_adapter(case.lang)
    with open(os.path.join(qdir, "qlpack.yml"), "w") as f:
        f.write(f"name: qlscout/{name}\nversion: 0.0.1\ndependencies:\n  {ad.pack}: \"*\"\n")
    with open(os.path.join(qdir, "Query.ql"), "w") as f:
        f.write(text)
    if not os.path.isfile(os.path.join(qdir, "codeql-pack.lock.yml")):
        subprocess.run([S.codeql_bin(), "pack", "install", qdir], capture_output=True, text=True, timeout=900)
    return os.path.join(qdir, "Query.ql")


# ------------------------------------------------------------------ B1
def run_b1(case: Case, threads: int = 0, **_) -> dict:
    """B1: the standard security-extended suite on both versions (Java and Python). runs/b1 holds the alerts of rules
    tagged with the case CWE (QLCoder's CodeQL baseline), runs/b1_all every alert."""
    from .gt import run_query_both

    t0 = time.time()
    rdir = _rdir(case, "b1")
    try:
        sar = run_query_both(case, S.SUITES[case.lang], os.path.join(rdir, "gt"), threads, cwe_filter=True)
    except subprocess.TimeoutExpired:
        return _save(rdir, {"cve": case.cve, "baseline": "B1", "status": "timeout", "codeql_runs": 2,
                            "seconds": round(time.time() - t0, 1)})
    adir = _rdir(case, "b1_all")
    os.makedirs(os.path.join(adir, "gt"), exist_ok=True)
    n_all = {}
    for side in ("old", "new"):
        src = sar[side].replace(".sarif", ".all.sarif")
        dst = os.path.join(adir, "gt", f"{side}.sarif")
        if not os.path.isfile(dst):
            shutil.copy2(src, dst)  # a hard link fails across devices (Kaggle overlay file systems)
        with open(dst) as f:
            n_all[side] = len(S.results(json.load(f)))
    with open(sar["old"]) as fo, open(sar["new"]) as fn:
        res = {"cve": case.cve, "baseline": "B1", "status": "accepted", "codeql_runs": 2, "seconds": round(time.time() - t0, 1),
               "alerts_old": len(S.results(json.load(fo))), "alerts_new": len(S.results(json.load(fn))),
               "all_alerts_old": n_all["old"], "all_alerts_new": n_all["new"]}
    _save(rdir, res)
    _save(adir, {**res, "baseline": "B1-all", "alerts_old": n_all["old"], "alerts_new": n_all["new"]})
    return res


# ------------------------------------------------------------------ B5
_CALLS = {
    "java": """import java
import Delta

from Call k, string f, int l
where f = k.getFile().getRelativePath() and l = k.getLocation().getStartLine() and changedLine(f, l)
select k.getCallee().getDeclaringType().getQualifiedName() + "." + k.getCallee().getName(), k.getEnclosingCallable().getName(), f
""",
    "python": """import python
import Delta

from Call k, string f, int l, string n
where f = k.getLocation().getFile().getRelativePath() and l = k.getLocation().getStartLine() and changedLine(f, l) and
  (n = k.getFunc().(Name).getId() or n = k.getFunc().(Attribute).getName())
select n, k.getScope().getName(), f
""",
}


_CALLS_IN = {  # every callee of the callables with a changed name (old version), to know what is really new
    "java": """import java

predicate changedName(string x) { %s }

from Call k
where k.getEnclosingCallable().fromSource() and changedName(k.getEnclosingCallable().getName())
select k.getCallee().getDeclaringType().getQualifiedName() + "." + k.getCallee().getName()
""",
    "python": """import python

predicate changedName(string x) { %s }

from Call k, string n
where changedName(k.getScope().getName()) and (n = k.getFunc().(Name).getId() or n = k.getFunc().(Attribute).getName())
select n
""",
}


def _ql_escape(s: str) -> str:
    """QL string literal body: backslashes and double quotes escaped, newlines removed."""
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").replace("\r", " ").replace("\t", " ")


def _ql_disj(vals) -> str:
    return " or ".join(f'x = "{_ql_escape(v)}"' for v in sorted(vals)) or "none()"


def _ql_set(name: str, vals: set) -> str:
    return f"predicate {name}(string x) {{ {_ql_disj(vals)} }}\n"


def _signature_query(case: Case, removed: set, added: set, names: set) -> str:
    head = f"/**\n * @name patch signature {case.cve}\n * @kind problem\n * @problem.severity error\n * @id qlscout/b5-{case.cve.lower()}\n */\n\n"
    preds = _ql_set("removedCallee", removed) + _ql_set("addedCallee", added) + _ql_set("changedName", names)
    if case.lang == "java":
        callee = 'k.getCallee().getDeclaringType().getQualifiedName() + "." + k.getCallee().getName()'
        return head + "import java\n\n" + preds + f"""
from Callable c
where c.fromSource() and changedName(c.getName()) and
  (not exists(string x | removedCallee(x)) or exists(Call k | k.getEnclosingCallable() = c and removedCallee({callee}))) and
  not exists(Call k | k.getEnclosingCallable() = c and addedCallee({callee}))
select c, "matches the vulnerable-code signature of {case.cve}"
"""
    callee = "calleeName(k)"
    preds += "string calleeName(Call k) { result = k.getFunc().(Name).getId() or result = k.getFunc().(Attribute).getName() }\n"
    return head + "import python\n\n" + preds + f"""
from Function c
where changedName(c.getName()) and
  (not exists(string x | removedCallee(x)) or exists(Call k | k.getScope() = c and removedCallee({callee}))) and
  not exists(Call k | k.getScope() = c and addedCallee({callee}))
select c, "matches the vulnerable-code signature of {case.cve}"
"""


def run_b5(case: Case, threads: int = 0, **_) -> dict:
    """B5: syntactic signature from the patch, no dataflow. Callees on removed lines (P-) that the fix dropped, and
    callees on added lines (P+) that the fix introduced; flag callables named like a changed callable that contain
    the first and lack the second."""
    from .. import facts as factsmod
    from ..codeql import CodeQL
    from ..diff import ql_changed_lines
    from ..lang import get as get_adapter
    from ..prepare import load_deltas
    from .gt import dbs

    t0 = time.time()
    rdir = _rdir(case, "b5")
    deltas = load_deltas(case.cve)
    if not deltas:
        return _save(rdir, {"cve": case.cve, "baseline": "B5", "status": "flagged", "codeql_runs": 0,
                            "seconds": round(time.time() - t0, 1), "summary": "diff has no non-test source change"})
    cq = CodeQL(S.codeql_bin(), os.path.join(rdir, "_cache"), threads=threads)
    ad = get_adapter(case.lang)
    rows = {}
    for side, db in dbs(case.cve).items():
        pdir = os.path.join(rdir, "packs", side)
        cq.write_pack(pdir, f"b5-{side}", ad.pack, {"Delta.qll": ql_changed_lines(deltas, side), "Calls.ql": _CALLS[case.lang]})
        rows[side] = cq.run_rows(os.path.join(pdir, "Calls.ql"), db, tag=f"b5:{side}")
    rem = {r[0] for r in rows["old"]}
    add = {r[0] for r in rows["new"]}
    names = {r[1] for side in rows for r in rows[side] if r[1]}
    names |= {n.rsplit(".", 1)[-1] for n in factsmod.delta_names(case.cve) or []}
    # a callee counts as introduced by the fix only if the changed callables never called it before
    pdir = os.path.join(rdir, "packs", "old_all")
    cq.write_pack(pdir, "b5-old-all", ad.pack, {"CallsIn.ql": _CALLS_IN[case.lang] % _ql_disj(names)})
    before = {r[0] for r in cq.run_rows(os.path.join(pdir, "CallsIn.ql"), dbs(case.cve)["old"], tag="b5:old_all")}
    removed, introduced = rem - add, add - rem - before
    q = _pack(os.path.join(rdir, "query"), case, _signature_query(case, removed, introduced, names), f"b5-{case.cve.lower()}")
    ok, msg = S.compiles(q)
    return _save(rdir, {"cve": case.cve, "baseline": "B5", "status": "accepted" if ok else "error",
                        "codeql_runs": cq.runs, "seconds": round(time.time() - t0, 1),
                        "signature": {"removed": sorted(removed), "added": sorted(introduced), "names": sorted(names)},
                        "degenerate": not removed and not introduced, **({} if ok else {"error": msg[-800:]})})


# ------------------------------------------------------------------ B4 / B9 / B10: LLM writes QL
SYSTEM = """You are an expert in CodeQL and application security. Given a vulnerability (CVE id, CWE, advisory text)
and the diff of its fix, write ONE CodeQL query in {lang} that reports the vulnerability on the vulnerable version of
the repository and reports nothing about it on the fixed version. Prefer a taint-tracking `@kind path-problem` query
(module Config implements DataFlow::ConfigSig, TaintTracking::Global<Config>, PathGraph). The query must compile
against {pack} of CodeQL CLI {version}.
The query must capture the underlying vulnerability pattern and its sanitization/fix mechanism in a generalizable
way: avoid hardcoding project-internal package/class/method names unless strictly unavoidable, and NEVER match file
paths or line numbers. Answer with the complete .ql file in the `query` field."""

DIFF_INLINE = 8000  # B4/B10: larger diffs are given as an index plus paging tools (not resent in every turn)
DIFF_ONESHOT = 16000  # B9 has no tools: the diff is cut here and the files left out are listed
# same limits as QLScout's agents (same budget): every tool result is cut at TOOL_CHARS characters and
# read_file returns at most READ_LINES lines per call (the agent pages with start/end)
TOOL_CHARS = 4000
READ_LINES = 150
CASE_TIMEOUT = int(os.environ.get("QL_BASELINE_CASE_TIMEOUT", "6600"))  # 110 min: inside the 140-min unit cap, like RGX

TOOLS_B4 = [
    {"name": "read_file", "description": "Read lines of a source file of the vulnerable ('old') or fixed ('new') version "
     "(at most 150 lines per call; page with start/end).",
     "parameters": {"type": "object", "properties": {"side": {"type": "string", "enum": ["old", "new"]},
                    "path": {"type": "string"}, "start": {"type": "integer"}, "end": {"type": "integer"}},
                    "required": ["side", "path"]}},
    {"name": "compile", "description": "Compile a complete query; returns errors.",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "run", "description": "Run a complete query on one version; returns the number of alerts and up to 20 "
     "alert locations. Each call costs one unit of the CodeQL budget (a query already run on that version is free).",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "side": {"type": "string", "enum": ["old", "new"]}},
                    "required": ["query", "side"]}},
]
TOOLS_DIFF = [
    {"name": "diff_index", "description": "Index of the fix diff: files and hunks (id, header, lines added/removed).",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "read_diff", "description": "Read diff hunks by id or all hunks of one file, 120 lines per page.",
     "parameters": {"type": "object", "properties": {"hunks": {"type": "array", "items": {"type": "integer"}},
                    "file": {"type": "string"}, "page": {"type": "integer"}}}},
]
TOOL_CHECK = {"name": "check", "description": "Run the query on both versions and evaluate the acceptance constraints "
              "computed from the diff: H2 (some alert flow passes the changed code on the vulnerable version), H3 (no "
              "alert flow passes the changed code on the fixed version), S1 (at most fp_budget alerts on the vulnerable "
              "version). Costs up to two units of the CodeQL budget (versions already run are free).",
              "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}
def _unescape(q: str) -> str:
    """A query the model JSON-escaped twice (one line holding literal \\n): decode it, as a human would read it.
    A formatting slip of the answer channel, not of the method; applied to every submission of every baseline."""
    if "\n" not in q and "\\n" in q:
        return q.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')
    return q


SCHEMA = {"type": "object", "properties": {"query": {"type": "string"}, "rationale": {"type": "string"}}, "required": ["query"]}


def _hunks(diff: str) -> list[dict]:
    out, cur_file, cur = [], "", None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            cur_file, cur = line.split(" b/", 1)[-1], None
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


def _diff_index(diff: str) -> dict:
    hunks = _hunks(diff)
    files: dict = {}
    for h in hunks:
        f = files.setdefault(h["file"], {"hunks": [], "added": 0, "removed": 0})
        f["hunks"].append(h["id"])
        f["added"] += h["added"]
        f["removed"] += h["removed"]
    return {"files": files, "hunks": [{k: h[k] for k in ("id", "file", "header", "added", "removed")} for h in hunks][:300],
            "total_hunks": len(hunks)}


def _read_diff(diff: str, hunks: list | None = None, file: str = "", page: int = 0) -> dict:
    sel = [h for h in _hunks(diff) if (hunks and h["id"] in hunks) or (file and h["file"] == file)] if (hunks or file) else _hunks(diff)
    lines = []
    for h in sel:
        lines.append(f"### hunk {h['id']} in {h['file']}")
        lines += h["lines"]
    per = 120
    return {"page": page, "pages": (len(lines) + per - 1) // per, "diff": "\n".join(lines[page * per:(page + 1) * per])}


def _diff_for_oneshot(diff: str) -> str:
    if len(diff) <= DIFF_ONESHOT:
        return diff
    cut = diff[:DIFF_ONESHOT]
    kept = {line.split(" b/", 1)[-1] for line in cut.splitlines() if line.startswith("diff --git ")}
    rest = sorted({line.split(" b/", 1)[-1] for line in diff.splitlines() if line.startswith("diff --git ")} - kept)
    return cut + f"\n... (diff cut at {DIFF_ONESHOT} characters; files not shown: {', '.join(rest[:50])})"


class _QLTools:
    """Tools of the LLM baselines. Compilation and SARIF results are cached by (sha1(query), side), so re-running or
    submitting a query already run costs nothing; budget exhaustion, query timeouts and CodeQL errors are reported
    to the agent as tool results (they never end the agent loop)."""

    def __init__(self, case: Case, rdir: str, budget: int, fp_budget: int, threads: int, diff: str = "",
                 t0: float | None = None, case_timeout: int = CASE_TIMEOUT):
        from ..prepare import tree_dir
        from .gt import dbs

        self.case, self.rdir, self.budget, self.fp, self.threads = case, rdir, budget, fp_budget, threads
        self.dbs = dbs(case.cve)
        with open(os.path.join(config.case_dir(case.cve), "prepared.json")) as f:
            meta = json.load(f)
        self.trees = {"old": tree_dir(case, meta["old"]), "new": tree_dir(case, meta["new"])}
        self.diff = diff
        self.runs = 0
        self.compile_cache: dict = {}
        self.sarif_cache: dict = {}
        self.t0, self.case_timeout = t0 or time.time(), case_timeout
        self.last_check: dict | None = None

    @staticmethod
    def _sha(text: str) -> str:
        return hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()[:16]

    def out_of_time(self) -> bool:
        return time.time() - self.t0 > self.case_timeout

    def _compile(self, text: str) -> tuple[bool, str, str]:
        h = self._sha(text)
        qdir = os.path.join(self.rdir, "work", f"q_{h}")
        q = os.path.join(qdir, "Query.ql")
        if h not in self.compile_cache:
            _pack(qdir, self.case, text, f"cand-{self.case.cve.lower()}")
            self.compile_cache[h] = S.compiles(q)
        ok, msg = self.compile_cache[h]
        return ok, msg, q

    def _sarif(self, text: str, q: str, side: str) -> dict:
        """SARIF of a compiled query on one side, or {"error": ...}; one budget unit per real run."""
        k = (self._sha(text), side)
        if k in self.sarif_cache:
            return self.sarif_cache[k]
        if self.out_of_time():
            return {"error": "time limit of this case reached; submit your best compiled query now", "runs_left": 0}
        if self.runs >= self.budget:
            return {"error": "CodeQL budget exhausted; submit your best compiled query now.", "runs_left": 0}
        self.runs += 1
        out = os.path.join(self.rdir, "work", f"{k[0]}_{side}.sarif")
        try:
            res = S.analyze(self.dbs[side], q, out, threads=self.threads,
                            timeout=max(60, min(1200, int(self.case_timeout - (time.time() - self.t0)))))
        except subprocess.TimeoutExpired:
            res = {"error": "query timed out after 1200s; simplify your taint configuration", "timed_out": True}
        except RuntimeError as e:
            res = {"error": f"query failed: {str(e)[-1500:]}"}
        self.sarif_cache[k] = res
        return res

    def call(self, name: str, a: dict):
        if isinstance(a.get("query"), str):
            a = {**a, "query": _unescape(a["query"])}
        if name == "read_file":
            side = a.get("side") if a.get("side") in self.trees else "old"
            p = os.path.normpath(os.path.join(self.trees[side], a.get("path", "")))
            if not p.startswith(self.trees[side]) or not os.path.isfile(p):
                return {"error": "no such file"}
            lines = _read(p).splitlines()
            s, e = max(int(a.get("start") or 1), 1), min(int(a.get("end") or len(lines)), len(lines))
            e = min(e, s + READ_LINES - 1)
            return "\n".join(f"{i}: {lines[i - 1]}" for i in range(s, e + 1))
        if name == "diff_index":
            return _diff_index(self.diff)
        if name == "read_diff":
            return _read_diff(self.diff, a.get("hunks"), a.get("file") or "", int(a.get("page") or 0))
        text = a.get("query", "")
        ok, msg, q = self._compile(text)
        if name == "compile" or not ok:
            return {"compiles": ok, "errors": "" if ok else msg[-3000:]}
        if name == "run":
            side = a.get("side") if a.get("side") in self.dbs else "old"
            data = self._sarif(text, q, side)
            if "error" in data:
                return {**data, "runs_left": self.budget - self.runs}
            rs = S.results(data)
            return {"alerts": len(rs), "locations": [S.locations(r)[:1] for r in rs[:20]], "runs_left": self.budget - self.runs}
        if name == "check":
            return self.check(text, q)
        return {"error": f"unknown tool {name}"}

    def check(self, text: str, q: str) -> dict:
        v = {}
        for side in ("old", "new"):
            data = self._sarif(text, q, side)
            if "error" in data:
                return {**data, "ok": False, "runs_left": self.budget - self.runs}
            v[side] = S.touches_region(data, S.region(self.case.cve, side))
        out = {"H2": v["old"]["touch"] > 0, "H3": v["new"]["touch"] == 0, "S1": v["old"]["alerts"] <= self.fp,
               "alerts_old": v["old"]["alerts"], "touch_old": v["old"]["touch"], "alerts_new": v["new"]["alerts"],
               "touch_new": v["new"]["touch"], "runs_left": self.budget - self.runs}
        out["ok"] = out["H2"] and out["H3"] and out["S1"]
        self.last_check = out
        return out


def _one_shot(cfg, system: str, user: str, transcript: list) -> dict:
    """B9: a single chat completion, no tools, no feedback; the query is the last ```ql block of the answer."""
    import re

    from ..agents.llm import _post

    payload = {"model": cfg.model, "temperature": cfg.temperature, "max_tokens": cfg.max_tokens,
               "messages": [{"role": "system", "content": system},
                            {"role": "user", "content": user + "\n\nAnswer with the complete query in one ```ql code block."}]}
    if cfg.reasoning_effort:
        payload["reasoning_effort"] = cfg.reasoning_effort
    if cfg.extra_body:
        payload.update(cfg.extra_body)
    resp = _post(cfg, payload)
    msg = resp["choices"][0]["message"]
    text = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    transcript.append({"turn": 0, "content": text, "reasoning_chars": len(reasoning),
                       "finish_reason": resp["choices"][0].get("finish_reason")})
    blocks = re.findall(r"```(?:ql|codeql)?\s*\n(.*?)```", text, flags=re.S)
    if not blocks:  # the answer was cut inside the reasoning: use a query the model already wrote there
        blocks = re.findall(r"```(?:ql|codeql)?\s*\n(.*?)```", reasoning, flags=re.S)
    query = blocks[-1] if blocks else text
    u = resp.get("usage") or {}
    return {"answer": {"query": query}, "errors": [] if blocks else ["no ```ql block; whole answer used"],
            "usage": {"prompt_tokens": u.get("prompt_tokens", 0), "completion_tokens": u.get("completion_tokens", 0)},
            "steps": 0}


def run_agent_ql(case: Case, mode: str = "b9", threads: int = 0, budget: int = 40, fp_budget: int = 20,
                 max_steps: int = 30, run: str | None = None, extra_user: str = "", **_) -> dict:
    """B9: one call, no tools. B4: tools read_file/compile/run (+ diff paging for large diffs), no constraint
    feedback. B10: B4 + `check`, and each submission is validated by H2, H3, S1 (from the diff; refused when the last
    submission still fails them). `run` names the run directory (default: the mode); `extra_user` is appended to the
    task (B12's refusal certificate)."""
    from ..agents.llm import LLMConfig, run_agent
    from ..lang import get as get_adapter

    config.load_dotenv()
    cfg = LLMConfig.from_env()
    # writing a whole .ql file after reasoning needs more output than RGX's JSON answers (8000 tokens cut it)
    cfg.max_tokens = max(cfg.max_tokens, int(os.environ.get("QL_BASELINE_MAX_TOKENS", "32000")))
    t0 = time.time()
    run = run or mode
    rdir = _rdir(case, run)
    ad = get_adapter(case.lang)
    version = (subprocess.run([S.codeql_bin(), "version", "--format=terse"], capture_output=True, text=True).stdout or "").strip()
    system = SYSTEM.format(lang=case.lang, pack=ad.pack, version=version)
    diff = _read(os.path.join(config.case_dir(case.cve), "diff.patch"))
    head = f"CVE: {case.cve}\nCWE: {case.cwe}\nRepository: {case.repo}\nAdvisory:\n{case.advisory or '(none)'}\n\n"
    tools = _QLTools(case, rdir, budget, fp_budget, threads, diff, t0)
    tool_list: list = []
    if mode == "b9":
        user = head + f"Fix diff (vulnerable 'old' -> fixed 'new'):\n{_diff_for_oneshot(diff)}"
    elif len(diff) <= DIFF_INLINE:
        user = head + f"Fix diff (vulnerable 'old' -> fixed 'new'):\n{diff}"
    else:
        user = head + ("The fix diff is large; its index is below. Read the hunks you need with read_diff.\n"
                       f"Diff index: {json.dumps(_diff_index(diff))[:6000]}")
        tool_list += TOOLS_DIFF
    if extra_user:
        user += "\n\n" + extra_user
    transcript: list = []
    validate = None
    steps, retries = 0, 0
    if mode in ("b4", "b10"):
        tool_list = list(TOOLS_B4) + tool_list + ([TOOL_CHECK] if mode == "b10" else [])
        steps, retries = max_steps, 2
    if mode == "b10":
        def validate(ans):
            v = tools.call("check", {"query": ans.get("query", "")})
            if "compiles" in v:
                return [f"does not compile: {v['errors'][-1500:]}"]
            if "error" in v:
                return [v["error"]]
            return [] if v["ok"] else [f"constraints failed: {json.dumps(v)}"]
    try:
        if mode == "b9":
            out = _one_shot(cfg, system, user, transcript)
        else:
            out = run_agent(cfg, system, user, tool_list, tools.call, max_steps=steps, transcript=transcript,
                            output_schema=SCHEMA, validate=validate, max_retries=retries, max_tool_chars=TOOL_CHARS)
    except Exception as e:  # noqa: BLE001
        log.warning("%s %s: agent failed: %s", mode, case.cve, e)
        return _save(rdir, {"cve": case.cve, "baseline": run.upper(), "status": "error", "error": str(e)[:800],
                            "codeql_runs": tools.runs, "seconds": round(time.time() - t0, 1)})
    with open(os.path.join(rdir, "agents.jsonl"), "w") as f:
        f.write(json.dumps({"role": mode, "model": cfg.model, "usage": out["usage"], "steps": out["steps"],
                            "transcript": transcript}, default=str) + "\n")
    text = _unescape((out.get("answer") or {}).get("query", ""))
    q = _pack(os.path.join(rdir, "query"), case, text, f"{run}-{case.cve.lower()}")
    ok, msg = S.compiles(q)
    status = "accepted" if ok else "invalid"  # the method's output does not compile: a failure, not a pipeline error
    extra = {}
    if mode == "b10" and ok:
        v = tools.call("check", {"query": text})  # cached: the last submission was checked by validate
        extra["verdict" if v.get("ok") else "last_verdict"] = v
        if not v.get("ok"):
            status = "refused"  # the method's own decision: the last submission fails the diff constraints
    shutil.rmtree(os.path.join(rdir, "work"), ignore_errors=True)
    return _save(rdir, {"cve": case.cve, "baseline": run.upper(), "status": status, "codeql_runs": tools.runs,
                        "seconds": round(time.time() - t0, 1), "usage": out["usage"], "model": cfg.model,
                        "errors": out.get("errors"), **extra, **({} if ok else {"compile_error": msg[-800:]})})


# ------------------------------------------------------------------ B12 / B12b: QLScout first, agent on refusals
BASE_RUN = os.environ.get("QL_HYBRID_BASE", "main_llm")


def _usage_of(rdir: str) -> dict:
    """Total LLM tokens of a run directory (agents.jsonl of RGX roles or of a baseline)."""
    u = {"prompt_tokens": 0, "completion_tokens": 0}
    p = os.path.join(rdir, "agents.jsonl")
    if os.path.isfile(p):
        with open(p) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                for k in u:
                    u[k] += (r.get("usage") or {}).get(k, 0)
    return u


def certificate(res: dict, max_chars: int = 6000) -> str:
    """The structured refusal certificate of a QLScout run, as text for the fallback agent: why it stopped, the
    open residuals (R2: changed code no flow reaches; R3: flows that survive every barrier tried on P+), the bug
    classes, propagation level and touch relation it searched, and the hypotheses it verified."""
    cert = {"reason": str(res.get("summary", ""))[:600], "bug_classes_searched": res.get("classes"),
            "levels_searched": res.get("levels"), "facts_partial": res.get("facts_partial") or {},
            "open_residuals": [{k: r.get(k) for k in ("id", "kind", "size", "data") if k in r} for r in res.get("residuals_open") or []][:12],
            "candidates_tried": [c.get("text") for c in res.get("candidates") or []][:8],
            "evidence": (res.get("evidence") or {}).get("pairs", [])[:12]}
    text = json.dumps(cert, default=str)
    if len(text) > max_chars:
        text = text[:max_chars] + "...(truncated)"
    return ("Structured Refusal Certificate from QLScout (a constraint-based search that could not explain this fix "
            "with taint flows through the changed code; residual R2 = changed code no flow reaches, R3 = flows that "
            "survive every barrier it tried on the fixed version). Use it to avoid what was already excluded and to "
            "look for what the taint language could not express (implicit flow, logic or authorization checks, "
            f"structural patterns):\n{text}")


def run_hybrid(case: Case, with_cert: bool = True, threads: int = 0, budget: int = 40, base: str | None = None, **kw) -> dict:
    """B12 (with_cert) / B12b: reuse the QLScout run `base` (main_llm): accepted -> its query (no extra cost);
    flagged -> flagged; refused -> B10 with the remaining CodeQL budget (at least 12), with or without the refusal
    certificate. Codeql runs and tokens are the sum of both stages."""
    t0 = time.time()
    run = "b12" if with_cert else "b12b"
    base = base or BASE_RUN
    rdir = _rdir(case, run)
    bdir = os.path.join(config.case_dir(case.cve), "runs", base)
    bres_p = os.path.join(bdir, "result.json")
    if not os.path.isfile(bres_p):
        return _save(rdir, {"cve": case.cve, "baseline": run.upper(), "status": "error", "error": f"no {base} result",
                            "seconds": 0})
    with open(bres_p) as f:
        bres = json.load(f)
    rgx_runs, rgx_usage = int(bres.get("codeql_runs") or 0), _usage_of(bdir)
    common = {"cve": case.cve, "baseline": run.upper(), "base_run": base, "used_certificate": False,
              "rgx_runs": rgx_runs, "rgx_status": bres.get("status")}
    if bres.get("status") in ("accepted", "flagged"):
        if bres["status"] == "accepted" and os.path.isdir(os.path.join(bdir, "query")):
            shutil.copytree(os.path.join(bdir, "query"), os.path.join(rdir, "query"), dirs_exist_ok=True)
        if bres["status"] == "accepted" and os.path.isfile(os.path.join(bdir, "gt.json")):
            shutil.copy2(os.path.join(bdir, "gt.json"), os.path.join(rdir, "gt.json"))
        return _save(rdir, {**common, "status": bres["status"], "source": "qlscout", "codeql_runs": rgx_runs,
                            "usage": rgx_usage, "seconds": round(time.time() - t0, 1), "summary": bres.get("summary")})
    if bres.get("status") != "refused":
        return _save(rdir, {**common, "status": "error", "error": f"{base} ended with {bres.get('status')}",
                            "seconds": 0})
    left = max(12, budget - rgx_runs)
    extra = certificate(bres) if with_cert else ""
    fb = run_agent_ql(case, mode="b10", threads=threads, budget=left, run=run, extra_user=extra, **kw)
    usage = {k: rgx_usage.get(k, 0) + (fb.get("usage") or {}).get(k, 0) for k in rgx_usage}
    return _save(rdir, {**fb, **common, "source": "agent_fallback", "used_certificate": with_cert,
                        "fallback_budget": left, "fallback_runs": fb.get("codeql_runs", 0),
                        "codeql_runs": rgx_runs + int(fb.get("codeql_runs") or 0), "fallback_usage": fb.get("usage"),
                        "usage": usage, "seconds": round(time.time() - t0 + float(bres.get("seconds") or 0), 1)})


# ------------------------------------------------------------------ dispatch
def run(bid: str, case: Case, **kw) -> dict:
    spec = REGISTRY[bid]
    if spec["kind"] != "runner":
        raise ValueError(f"{bid} is a {spec['kind']} baseline, not a runner")
    fn = globals()[spec["fn"]]
    fixed = {k: spec[k] for k in ("mode", "with_cert") if k in spec}
    return fn(case, **fixed, **kw)


def _batch_worker(item: tuple) -> list[dict]:
    bid, cases, threads = item
    out = []
    for case in cases:  # cases of one repository in sequence: they may share database paths and caches
        t = time.time()
        try:
            r = run(bid, case, threads=threads)
        except Exception as e:  # noqa: BLE001
            r = {"cve": case.cve, "status": "error", "error": str(e)[:800]}
        log.info("%s %s: %s (%.0fs)", bid, case.cve, r.get("status"), time.time() - t)
        out.append(r)
    return out


def run_batch(bid: str, cases: list[Case], workers: int = 2, threads: int = 2) -> list[dict]:
    """Run one baseline on many cases locally with a process pool; cases of the same repository share a worker."""
    from multiprocessing import Pool

    groups: dict = {}
    for c in cases:
        groups.setdefault(c.slug, []).append(c)
    items = [(bid, g, threads) for g in sorted(groups.values(), key=len, reverse=True)]
    if workers <= 1:
        return [r for it in items for r in _batch_worker(it)]
    with Pool(workers) as pool:
        return [r for rs in pool.imap_unordered(_batch_worker, items) for r in rs]
