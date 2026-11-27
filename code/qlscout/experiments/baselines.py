from __future__ import annotations

import json
import os
import subprocess
import time

from .. import config
from ..model import Case
from . import sarif as S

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
    json.dump(result, open(os.path.join(rdir, "result.json"), "w"), indent=2, default=str)
    return result


def _pack(qdir: str, case: Case, text: str, name: str) -> str:
    from ..lang import get as get_adapter

    os.makedirs(qdir, exist_ok=True)
    for f in os.listdir(qdir):
        if f.endswith((".ql", ".qll")):
            os.remove(os.path.join(qdir, f))
    ad = get_adapter(case.lang)
    open(os.path.join(qdir, "qlpack.yml"), "w").write(f"name: qlscout/{name}\nversion: 0.0.1\ndependencies:\n  {ad.pack}: \"*\"\n")
    open(os.path.join(qdir, "Query.ql"), "w").write(text)
    if not os.path.isfile(os.path.join(qdir, "codeql-pack.lock.yml")):
        subprocess.run([S.codeql_bin(), "pack", "install", qdir], capture_output=True, text=True, timeout=900)
    return os.path.join(qdir, "Query.ql")


# ------------------------------------------------------------------ B1
def run_b1(case: Case, threads: int = 0, **_) -> dict:
    """B1: the standard security-extended suite. Writes runs/b1 (CWE-matched alerts) and runs/b1_all."""
    from .gt import run_query_both

    t0 = time.time()
    rdir = _rdir(case, "b1")
    sar = run_query_both(case, S.SUITES[case.lang], os.path.join(rdir, "gt"), threads, cwe_filter=True)
    res = {"cve": case.cve, "baseline": "B1", "status": "accepted", "codeql_runs": 2, "seconds": round(time.time() - t0, 1),
           "alerts_old": len(S.results(json.load(open(sar["old"])))), "alerts_new": len(S.results(json.load(open(sar["new"]))))}
    _save(rdir, res)
    adir = _rdir(case, "b1_all")
    os.makedirs(os.path.join(adir, "gt"), exist_ok=True)
    for side in ("old", "new"):
        src = sar[side].replace(".sarif", ".all.sarif")
        dst = os.path.join(adir, "gt", f"{side}.sarif")
        if not os.path.isfile(dst):
            os.link(src, dst) if os.name != "nt" else json.dump(json.load(open(src)), open(dst, "w"))
    _save(adir, {**res, "baseline": "B1-all"})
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


def _ql_set(name: str, vals: set) -> str:
    body = " or ".join(f'x = "{v}"' for v in sorted(vals)) or "none()"
    return f"predicate {name}(string x) {{ {body} }}\n"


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
    from ..prepare import load_deltas
    from .gt import dbs

    t0 = time.time()
    rdir = _rdir(case, "b5")
    deltas = load_deltas(case.cve)
    cq = CodeQL(S.codeql_bin(), os.path.join(rdir, "_cache"), threads=threads)
    from ..lang import get as get_adapter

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
    body = " or ".join(f'x = "{n}"' for n in sorted(names)) or "none()"
    cq.write_pack(pdir, "b5-old-all", ad.pack, {"CallsIn.ql": _CALLS_IN[case.lang] % body})
    before = {r[0] for r in cq.run_rows(os.path.join(pdir, "CallsIn.ql"), dbs(case.cve)["old"], tag="b5:old_all")}
    removed, introduced = rem - add, add - rem - before
    q = _pack(os.path.join(rdir, "query"), case, _signature_query(case, removed, introduced, names), f"b5-{case.cve.lower()}")
    ok, msg = S.compiles(q)
    return _save(rdir, {"cve": case.cve, "baseline": "B5", "status": "accepted" if ok else "error",
                        "codeql_runs": cq.runs, "seconds": round(time.time() - t0, 1),
                        "signature": {"removed": sorted(removed), "added": sorted(introduced), "names": sorted(names)},
                        **({} if ok else {"error": msg[-800:]})})


# ------------------------------------------------------------------ B4 / B9 / B10: LLM writes QL
SYSTEM = """You are an expert in CodeQL and application security. Given a vulnerability (CVE id, CWE, advisory text)
and the diff of its fix, write ONE CodeQL query in {lang} that reports the vulnerability on the vulnerable version of
the repository and reports nothing about it on the fixed version. Prefer a taint-tracking `@kind path-problem` query
(module Config implements DataFlow::ConfigSig, TaintTracking::Global<Config>, PathGraph). The query must compile
against {pack} of CodeQL CLI {version}. Answer with the complete .ql file in the `query` field."""

TOOLS_B4 = [
    {"name": "read_file", "description": "Read lines of a source file of the vulnerable ('old') or fixed ('new') version.",
     "parameters": {"type": "object", "properties": {"side": {"type": "string", "enum": ["old", "new"]},
                    "path": {"type": "string"}, "start": {"type": "integer"}, "end": {"type": "integer"}},
                    "required": ["side", "path"]}},
    {"name": "compile", "description": "Compile a complete query; returns errors.",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "run", "description": "Run a complete query on one version; returns the number of alerts and up to 20 "
     "alert locations. Each call costs one unit of the CodeQL budget.",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "side": {"type": "string", "enum": ["old", "new"]}},
                    "required": ["query", "side"]}},
]
TOOL_CHECK = {"name": "check", "description": "Run the query on both versions and evaluate the acceptance constraints "
              "computed from the diff: H2 (some alert flow passes the changed code on the vulnerable version), H3 (no "
              "alert flow passes the changed code on the fixed version), S1 (at most fp_budget alerts on the vulnerable "
              "version). Costs two units of the CodeQL budget.",
              "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}
SCHEMA = {"type": "object", "properties": {"query": {"type": "string"}, "rationale": {"type": "string"}}, "required": ["query"]}


class _QLTools:
    def __init__(self, case: Case, rdir: str, budget: int, fp_budget: int, threads: int):
        from .gt import dbs

        self.case, self.rdir, self.budget, self.fp, self.threads = case, rdir, budget, fp_budget, threads
        self.dbs = dbs(case.cve)
        meta = json.load(open(os.path.join(config.case_dir(case.cve), "prepared.json")))
        from ..prepare import tree_dir

        self.trees = {"old": tree_dir(case, meta["old"]), "new": tree_dir(case, meta["new"])}
        self.runs = 0
        self.n = 0

    def _write(self, text: str) -> str:
        self.n += 1
        return _pack(os.path.join(self.rdir, "work", "q"), self.case, text, f"cand-{self.case.cve.lower()}")

    def _sarif(self, q: str, side: str) -> dict:
        if self.runs >= self.budget:
            raise RuntimeError(f"CodeQL budget of {self.budget} runs used")
        self.runs += 1
        return S.analyze(self.dbs[side], q, os.path.join(self.rdir, "work", f"{side}.sarif"), threads=self.threads, timeout=1200)

    def call(self, name: str, a: dict):
        if name == "read_file":
            p = os.path.normpath(os.path.join(self.trees[a["side"]], a["path"]))
            if not p.startswith(self.trees[a["side"]]) or not os.path.isfile(p):
                return {"error": "no such file"}
            lines = open(p, errors="replace").read().splitlines()
            s, e = max(int(a.get("start") or 1), 1), min(int(a.get("end") or len(lines)), len(lines))
            e = min(e, s + 400)
            return "\n".join(f"{i}: {lines[i - 1]}" for i in range(s, e + 1))
        q = self._write(a["query"])
        ok, msg = S.compiles(q)
        if name == "compile" or not ok:
            return {"compiles": ok, "errors": "" if ok else msg[-3000:]}
        if name == "run":
            data = self._sarif(q, a["side"])
            rs = S.results(data)
            return {"alerts": len(rs), "locations": [S.locations(r)[:1] for r in rs[:20]], "runs_left": self.budget - self.runs}
        if name == "check":
            return self.check(q)
        return {"error": f"unknown tool {name}"}

    def check(self, q: str) -> dict:
        v = {}
        for side in ("old", "new"):
            v[side] = S.touches_region(self._sarif(q, side), S.region(self.case.cve, side))
        out = {"H2": v["old"]["touch"] > 0, "H3": v["new"]["touch"] == 0, "S1": v["old"]["alerts"] <= self.fp,
               "alerts_old": v["old"]["alerts"], "touch_old": v["old"]["touch"], "alerts_new": v["new"]["alerts"],
               "touch_new": v["new"]["touch"], "runs_left": self.budget - self.runs}
        out["ok"] = out["H2"] and out["H3"] and out["S1"]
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
                 max_steps: int = 30, **_) -> dict:
    """B9: one call, no tools. B4: tools read_file/compile/run, no constraint feedback. B10: B4 + `check`, and each
    submission is validated by H2, H3, S1 (from the diff; the run is refused when the last submission fails them)."""
    from ..agents.llm import LLMConfig, run_agent
    from ..codeql import CodeQL
    from ..lang import get as get_adapter

    config.load_dotenv()
    cfg = LLMConfig.from_env()
    # writing a whole .ql file after reasoning needs more output than RGX's JSON answers (8000 tokens cut it)
    cfg.max_tokens = max(cfg.max_tokens, int(os.environ.get("QL_BASELINE_MAX_TOKENS", "32000")))
    t0 = time.time()
    rdir = _rdir(case, mode)
    ad = get_adapter(case.lang)
    version = (subprocess.run([S.codeql_bin(), "version", "--format=terse"], capture_output=True, text=True).stdout or "").strip()
    system = SYSTEM.format(lang=case.lang, pack=ad.pack, version=version)
    diff = open(os.path.join(config.case_dir(case.cve), "diff.patch")).read()
    user = (f"CVE: {case.cve}\nCWE: {case.cwe}\nRepository: {case.repo}\nAdvisory:\n{case.advisory or '(none)'}\n\n"
            f"Fix diff (vulnerable 'old' -> fixed 'new'):\n{diff[:40000]}")
    tools = _QLTools(case, rdir, budget, fp_budget, threads)
    transcript: list = []
    validate = None
    tool_list: list = []
    steps, retries = 0, 0
    if mode in ("b4", "b10"):
        tool_list = list(TOOLS_B4) + ([TOOL_CHECK] if mode == "b10" else [])
        steps, retries = max_steps, 2
    if mode == "b10":
        def validate(ans):
            v = tools.call("check", {"query": ans.get("query", "")})
            if "compiles" in v:
                return [f"does not compile: {v['errors'][-1500:]}"]
            return [] if v["ok"] else [f"constraints failed: {json.dumps(v)}"]
    try:
        if mode == "b9":
            out = _one_shot(cfg, system, user, transcript)
        else:
            out = run_agent(cfg, system, user, tool_list, tools.call, max_steps=steps, transcript=transcript,
                            output_schema=SCHEMA, validate=validate, max_retries=retries)
    except Exception as e:  # noqa: BLE001
        return _save(rdir, {"cve": case.cve, "baseline": mode.upper(), "status": "error", "error": str(e)[:800],
                            "codeql_runs": tools.runs, "seconds": round(time.time() - t0, 1)})
    with open(os.path.join(rdir, "agents.jsonl"), "w") as f:
        f.write(json.dumps({"role": mode, "model": cfg.model, "usage": out["usage"], "steps": out["steps"],
                            "transcript": transcript}, default=str) + "\n")
    text = (out.get("answer") or {}).get("query", "")
    q = _pack(os.path.join(rdir, "query"), case, text, f"{mode}-{case.cve.lower()}")
    ok, msg = S.compiles(q)
    status = "accepted" if ok else "invalid"  # the method's output does not compile: a failure, not a pipeline error
    if mode == "b10" and out.get("errors"):
        status = "refused"  # the method's own decision: the last submission failed the diff constraints
    return _save(rdir, {"cve": case.cve, "baseline": mode.upper(), "status": status, "codeql_runs": tools.runs,
                        "seconds": round(time.time() - t0, 1), "usage": out["usage"], "model": cfg.model,
                        "errors": out.get("errors"), **({} if ok else {"compile_error": msg[-800:]})})


def run(bid: str, case: Case, **kw) -> dict:
    spec = REGISTRY[bid]
    if spec["kind"] != "runner":
        raise ValueError(f"{bid} is a {spec['kind']} baseline, not a runner")
    fn = globals()[spec["fn"]]
    return fn(case, **({"mode": spec["mode"]} if "mode" in spec else {}), **kw)
