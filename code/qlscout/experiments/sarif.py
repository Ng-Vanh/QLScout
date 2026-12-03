from __future__ import annotations

import csv
import io
import json
import os
import subprocess

from .. import config

# Verbatim from QLCoder (src/queries/fetch_class_locs.ql, fetch_func_locs.ql), commit b879ac2.
JAVA_CLASS_LOCS = """import java

from
  RefType c
where
  c.fromSource() and
  c.getName() != ""
select
  c.getName() as name,
  c.getFile().getRelativePath() as file,
  c.getLocation().getStartLine() as start_line,
  c.getLocation().getEndLine() + c.getTotalNumberOfLines() as end_line
"""
JAVA_FUNC_LOCS = JAVA_CLASS_LOCS.replace("RefType c", "Method c")

# Python analogue (no published Python numbers exist; used for D-dev-P / D-test-P only).
PY_CLASS_LOCS = """import python

// the location of a Python class is its header line only: the end of the class is the last line of anything
// inside it, so that a method of the class has an enclosing class (as with QLCoder's Java ranges)
from Class c, int endLine
where exists(c.getLocation().getFile().getRelativePath()) and
  endLine = max(int l | l = c.getLocation().getEndLine() or
    exists(AstNode n | n.getScope().getEnclosingScope*() = c and l = n.getLocation().getEndLine()) | l)
select c.getName() as name, c.getLocation().getFile().getRelativePath() as file,
  c.getLocation().getStartLine() as start_line, endLine as end_line
"""
PY_FUNC_LOCS = """import python

from Function c
where exists(c.getLocation().getFile().getRelativePath())
select c.getName() as name, c.getLocation().getFile().getRelativePath() as file,
  c.getLocation().getStartLine() as start_line, c.getLocation().getEndLine() as end_line
"""

PACKS = {"java": ("codeql/java-all", JAVA_CLASS_LOCS, JAVA_FUNC_LOCS),
         "python": ("codeql/python-all", PY_CLASS_LOCS, PY_FUNC_LOCS)}

SUITES = {"java": "codeql/java-queries:codeql-suites/java-security-extended.qls",
          "python": "codeql/python-queries:codeql-suites/python-security-extended.qls"}


def codeql_bin() -> str:
    return config.default_codeql()


def _run(args: list[str], timeout: int) -> subprocess.CompletedProcess:
    ram = os.environ.get("QLSCOUT_RAM")  # cap the evaluator heap when several workers share a machine
    if ram and args[:2] in (["database", "analyze"], ["query", "run"]):
        args = [*args, f"--ram={ram}"]
    p = subprocess.run([codeql_bin(), *args], capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"codeql {' '.join(args[:2])}: {(p.stderr or p.stdout).strip()[-2000:]}")
    return p


def _pack(lang: str) -> str:
    dep, cls, fn = PACKS[lang]
    d = os.path.join(config.WORK, "_eval_packs", lang)
    if not os.path.isfile(os.path.join(d, "codeql-pack.lock.yml")) or \
            not os.path.isfile(os.path.join(d, "ClassLocs.ql")) or open(os.path.join(d, "ClassLocs.ql")).read() != cls:
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "qlpack.yml"), "w").write(f"name: qlscout/eval-{lang}\nversion: 0.0.1\ndependencies:\n  {dep}: \"*\"\n")
        open(os.path.join(d, "ClassLocs.ql"), "w").write(cls)
        open(os.path.join(d, "FuncLocs.ql"), "w").write(fn)
        _run(["pack", "install", d], 900)
    return d


def structure(cve: str, side: str, db: str, lang: str, threads: int = 0, timeout: int = 3600) -> dict:
    """{'classes': [...], 'methods': [...]} rows (name, file, start_line, end_line); cached per case and side."""
    out = os.path.join(config.case_dir(cve), "structure", side)
    paths = {k: os.path.join(out, f"{k}.csv") for k in ("classes", "methods")}
    if not all(os.path.isfile(p) for p in paths.values()):
        os.makedirs(out, exist_ok=True)
        pack = _pack(lang)
        for k, q in (("classes", "ClassLocs.ql"), ("methods", "FuncLocs.ql")):
            bqrs = os.path.join(out, k + ".bqrs")
            _run(["query", "run", "--database", db, "--output", bqrs, *([f"--threads={threads}"] if threads else []),
                  os.path.join(pack, q)], timeout)
            text = _run(["bqrs", "decode", "--format=csv", bqrs], 600).stdout
            open(paths[k] + ".tmp", "w").write(text)
            os.replace(paths[k] + ".tmp", paths[k])
            os.remove(bqrs)
    return structure_cached(cve, side)


def structure_cached(cve: str, side: str) -> dict:
    out = os.path.join(config.case_dir(cve), "structure", side)
    res = {}
    for k in ("classes", "methods"):
        rows = csv.DictReader(open(os.path.join(out, f"{k}.csv")))
        res[k] = [(r["name"], r["file"], int(r["start_line"]), int(r["end_line"])) for r in rows
                  if r.get("start_line") not in (None, "") and r.get("end_line") not in (None, "")]
    return res


def analyze(db: str, query: str, out: str, threads: int = 0, timeout: int = 3600, extra: list[str] | None = None) -> dict:
    """`codeql database analyze` to SARIF (query file, pack dir or suite). Returns the parsed SARIF."""
    os.makedirs(os.path.dirname(out), exist_ok=True)
    args = ["database", "analyze", db, query, "--format=sarif-latest", f"--output={out}", "--rerun",
            "--no-sarif-add-snippets", *([f"--threads={threads}"] if threads else []), *(extra or [])]
    _run(args, timeout)
    return json.load(open(out))


def compiles(query: str, timeout: int = 600) -> tuple[bool, str]:
    p = subprocess.run([codeql_bin(), "query", "compile", "--check-only", query], capture_output=True, text=True, timeout=timeout)
    return p.returncode == 0, ((p.stderr or "") + (p.stdout or "")).strip()[-3000:]


# ------------------------------------------------------------------ SARIF views (no ground truth)
def results(sarif: dict) -> list[dict]:
    return [r for run in sarif.get("runs", []) for r in run.get("results", [])]


def rule_cwes(sarif: dict) -> dict:
    """rule id -> set of CWE numbers from the rule tags (external/cwe/cwe-079)."""
    out = {}
    for run in sarif.get("runs", []):
        drv = run.get("tool", {}).get("driver", {})
        for comp in [drv, *run.get("tool", {}).get("extensions", [])]:
            for rule in comp.get("rules", []):
                tags = (rule.get("properties") or {}).get("tags") or []
                out[rule.get("id")] = {int(t.rsplit("-", 1)[1]) for t in tags if t.startswith("external/cwe/cwe-")
                                       and t.rsplit("-", 1)[1].isdigit()}
    return out


def filter_cwe(sarif: dict, cwe: str) -> dict:
    """Keep only the results of rules tagged with the case CWE (how QLCoder ran its CodeQL baseline: one query per CWE)."""
    num = int("".join(ch for ch in cwe if ch.isdigit()) or -1)
    cw = rule_cwes(sarif)
    out = json.loads(json.dumps(sarif))
    for run in out.get("runs", []):
        run["results"] = [r for r in run.get("results", []) if num in cw.get(r.get("ruleId"), set())]
    return out


def flows(result: dict) -> list[list[tuple[str, int]]]:
    """Each code flow as a list of (uri, line); a problem query result is one flow of its primary locations."""
    out = []
    for cf in result.get("codeFlows", []):
        for tf in cf.get("threadFlows", []):
            out.append([_loc(l.get("location", {})) for l in tf.get("locations", [])])
    return [[x for x in f if x[0]] for f in out]


def locations(result: dict) -> list[tuple[str, int]]:
    return [x for x in (_loc(l) for l in result.get("locations", [])) if x[0]]


def _loc(loc: dict) -> tuple[str, int]:
    pl = loc.get("physicalLocation", {})
    uri = pl.get("artifactLocation", {}).get("uri", "").replace("file://", "")
    return uri, int(pl.get("region", {}).get("startLine") or 0)


def touches_region(sarif: dict, region: dict) -> dict:
    """Diff-derived checks for free-form queries (B4, B9, B10): alerts, and alerts whose flow passes the changed
    region. `region`: file -> list of (start, end) line spans on this side. Uses only the diff, never ground truth.
    """
    rs = results(sarif)
    touch = 0
    for r in rs:
        fl = flows(r) or [locations(r)]
        if any(a <= line <= b for f in fl for uri, line in f for a, b in region.get(uri, ())):
            touch += 1
    return {"alerts": len(rs), "touch": touch}


def region(cve: str, side: str) -> dict:
    """The changed region ΔV of one side: spans of the changed callables (facts/<side>/delta.json, the same region
    RGX uses for H2/H3); falls back to the changed lines of the diff when facts are missing."""
    out: dict = {}
    p = os.path.join(config.case_dir(cve), "facts", side, "delta.json")
    if os.path.isfile(p):
        for _name, file, start, end, *_ in json.load(open(p)):
            out.setdefault(file, []).append((int(start), int(end)))
        return out
    for r in json.load(open(os.path.join(config.case_dir(cve), "delta.json"))):
        path, lines = (r["old_path"], r["removed"]) if side == "old" else (r["new_path"], r["added"])
        out.setdefault(path, []).extend((x, x) for x in lines)
    return out


def write_csv(path: str, rows: list[dict]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    keys: list = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=keys)
    w.writeheader()
    for r in rows:
        w.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in r.items()})
    open(path, "w").write(buf.getvalue())
