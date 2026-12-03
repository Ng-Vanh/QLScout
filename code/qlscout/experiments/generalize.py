from __future__ import annotations

import argparse
import ast
import builtins
import hashlib
import io
import json
import keyword
import logging
import os
import re
import shutil
import subprocess
import tokenize

from .. import config
from ..model import Case

log = logging.getLogger(__name__)

# ------------------------------------------------------------------ X2a: names to rename
JAVA_OCCURRENCES = """import java

/** A method that must keep its name: it overrides or implements a method declared outside the repository, or a
 * repository method that such a method overrides (renaming either end would break the dispatch). */
predicate overridesExternal(Method m) { exists(Method e | m.overrides+(e) and not e.fromSource()) }

predicate keepMethod(Method m) {
  overridesExternal(m) or m.hasName("main")
  or exists(Method k | overridesExternal(k) and k.overrides+(m))
}

bindingset[n]
predicate ident(string n) { n.regexpMatch("[A-Za-z_][A-Za-z0-9_]*") }

predicate renType(RefType t) {
  t.fromSource() and not t instanceof AnonymousClass and not t instanceof TypeVariable and ident(t.getName())
}

predicate renMethod(Method m) { m.fromSource() and not keepMethod(m) and ident(m.getName()) }

predicate renField(Field f) { f.fromSource() and not f.hasName("serialVersionUID") and ident(f.getName()) }

predicate renVar(Variable v) {
  renField(v)
  or v.(Parameter).getCallable().fromSource() and ident(v.getName())
  or v.(LocalVariableDecl).getCallable().fromSource() and ident(v.getName())
}

/** Where the name token of a qualified access starts: right after its qualifier. */
predicate after(Expr q, int line, int col) { line = q.getLocation().getEndLine() and col = q.getLocation().getEndColumn() + 1 }

predicate at(Location l, int line, int col) { line = l.getStartLine() and col = l.getStartColumn() }

/** (file, line, column, name): the first identifier token `name` at or after (line, column) is renamed. */
predicate occ(File f, int line, int col, string n) {
  // declarations
  exists(RefType t | renType(t) and f = t.getFile() and at(t.getLocation(), line, col) and n = t.getName())
  or exists(Constructor c | c.fromSource() and renType(c.getDeclaringType()) and f = c.getFile() and
      at(c.getLocation(), line, col) and n = c.getDeclaringType().getName())
  or exists(Method m | renMethod(m) and f = m.getFile() and at(m.getLocation(), line, col) and n = m.getName())
  or exists(Field fd | renField(fd) and f = fd.getFile() and at(fd.getLocation(), line, col) and n = fd.getName())
  or exists(Parameter p | renVar(p) and f = p.getFile() and at(p.getLocation(), line, col) and n = p.getName())
  or exists(LocalVariableDeclExpr e | renVar(e.getVariable()) and f = e.getFile() and at(e.getLocation(), line, col) and
      n = e.getName())
  // references
  or exists(TypeAccess ta, RefType t | t = ta.getType().(RefType).getSourceDeclaration() and renType(t) and
      f = ta.getFile() and at(ta.getLocation(), line, col) and n = t.getName())
  or exists(MethodCall mc, Method m | m = mc.getMethod().getSourceDeclaration() and renMethod(m) and f = mc.getFile() and
      n = m.getName() and (if exists(mc.getQualifier()) then after(mc.getQualifier(), line, col) else at(mc.getLocation(), line, col)))
  or exists(VarAccess va, Variable v | v = va.getVariable().(Field) and renVar(v) and f = va.getFile() and
      n = v.getName() and (if exists(va.getQualifier()) then after(va.getQualifier(), line, col) else at(va.getLocation(), line, col)))
  or exists(VarAccess va, Variable v | v = va.getVariable() and not v instanceof Field and renVar(v) and f = va.getFile() and
      at(va.getLocation(), line, col) and n = v.getName())
  or exists(MemberRefExpr r, Method m | m = r.getReferencedCallable().(Method).getSourceDeclaration() and renMethod(m) and
      f = r.getFile() and after(r.getQualifier(), line, col) and n = m.getName())
  or exists(Annotation a, RefType t | t = a.getType() and renType(t) and f = a.getFile() and at(a.getLocation(), line, col) and
      n = t.getName())
  or exists(ImportType i, RefType t | t = i.getImportedType() and renType(t) and f = i.getFile() and
      at(i.getLocation(), line, col) and n = t.getName())
  or exists(ImportStaticTypeMember i, string m | f = i.getFile() and at(i.getLocation(), line, col) and m = i.getName() and n = m and
      (exists(Method x | x.getDeclaringType() = i.getTypeHoldingImport() and x.hasName(m) and renMethod(x)) or
       exists(Field x | x.getDeclaringType() = i.getTypeHoldingImport() and x.hasName(m) and renField(x))))
}

/** Parameters and locals: their whole callable (build-mode none drops statements it cannot resolve, and with them
 * the accesses; a variable-shaped token of the same name inside the callable is that variable). */
predicate scope(File f, int line, int endLine, string n) {
  exists(Callable c, Variable v |
    c.fromSource() and f = c.getFile() and line = c.getLocation().getStartLine() and endLine = c.getBody().getLocation().getEndLine() and
    renVar(v) and n = v.getName() and
    (v.(Parameter).getCallable() = c or v.(LocalVariableDecl).getCallable() = c))
}

from File f, int line, string col, string n
where exists(f.getRelativePath()) and
  (exists(int c | occ(f, line, c, n) and col = c.toString()) or exists(int e | scope(f, line, e, n) and col = "-" + e.toString()))
select f.getRelativePath(), line.toString(), col, n
"""

JAVA_KEYWORDS = set("""abstract assert boolean break byte case catch char class const continue default do double else
enum extends final finally float for goto if implements import instanceof int interface long native new package
private protected public return short static strictfp super switch synchronized this throw throws transient try void
volatile while true false null var record yield sealed permits non-sealed""".split())


def new_name(n: str) -> str:
    return "q" + hashlib.sha1(n.encode()).hexdigest()[:10]


def java_occurrences(db: str, threads: int = 2) -> dict:
    """{relative file: {(line, col, name), ...}}: every declaration of, and reference to, a type / method / field /
    parameter / local declared in the repository, except methods bound to external ones (overrides)."""
    from ..codeql import CodeQL

    d = os.path.join(os.path.dirname(db.rstrip("/")), "_x2a_occ")
    cq = CodeQL(config.default_codeql(), os.path.join(d, "_cache"), threads=threads)
    cq.timeout = 3600
    cq.write_pack(d, "x2a-occ", "codeql/java-all", {"Occ.ql": JAVA_OCCURRENCES})
    out: dict = {}
    for f, line, col, n in cq.run_rows(os.path.join(d, "Occ.ql"), db, tag="x2a:occ"):
        if n not in JAVA_KEYWORDS:  # col "-<end line>": every variable-shaped token `n` from `line` to the end line
            out.setdefault(f, set()).add((int(line), int(col), n))
    return out


_JAVA_TOKEN = re.compile(r'"""(?:.|\n)*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*(?:.|\n)*?\*/'
                         r"|[A-Za-z_$][A-Za-z0-9_$]*|.", re.S)


def rename_java(text: str, occ: set) -> tuple[str, set]:
    """Rename, for each (line, col, name) of `occ`, the first identifier token `name` at or after that position (up
    to 3 lines further: a qualified name may continue on the next line). Literals, comments, layout are kept."""
    toks, line, col = [], 1, 1  # identifier tokens with their 1-based (line, col)
    for m in _JAVA_TOKEN.finditer(text):
        t = m.group(0)
        if t[0].isalpha() or t[0] in "_$":
            toks.append([line, col, t, m.start(), m.end()])
        nl = t.count("\n")
        if nl:
            line += nl
            col = len(t) - t.rfind("\n")
        else:
            col += len(t)
    by_line: dict = {}
    for i, t in enumerate(toks):
        by_line.setdefault(t[0], []).append(i)
    hit, renamed = set(), set()
    for ln, c, n in sorted(occ):
        if c < 0:  # scope row: every token `n` of lines ln..-c not used as a member (`.n`) nor called (`n(`)
            for L in range(ln, -c + 1):
                for i in by_line.get(L, ()):
                    a, b = toks[i][3], toks[i][4]
                    if toks[i][2] == n and not text[:a].rstrip().endswith(".") and not text[b:].lstrip().startswith("("):
                        hit.add(i)
                        renamed.add(n)
            continue
        for L in range(ln, ln + 4):
            j = next((i for i in by_line.get(L, ()) if toks[i][2] == n and (L > ln or toks[i][1] >= c)), None)
            if j is not None:
                hit.add(j)
                renamed.add(n)
                break
    out, last = [], 0
    for j in sorted(hit):
        _, _, n, a, b = toks[j]
        out.append(text[last:a])
        out.append(new_name(n))
        last = b
    out.append(text[last:])
    return "".join(out), renamed


_BUILTIN_MEMBERS = set().union(*(dir(t) for t in (str, bytes, bytearray, list, dict, set, frozenset, tuple, int, float,
                                                     complex, object, BaseException, type)))


def _root_name(node) -> str | None:
    while isinstance(node, (ast.Attribute, ast.Call, ast.Subscript)):
        node = node.func if isinstance(node, ast.Call) else node.value
    return node.id if isinstance(node, ast.Name) else None


def python_names(tree: str) -> set:
    """Names declared in the repository (classes, functions, methods, parameters, assigned names), minus what must
    keep its name for imports and external bindings:
      - module and package names (path segments of the .py files) and names listed in `__all__`;
      - names imported from external modules, members of builtin types, builtins, keywords, dunders;
      - attributes used on anything but self / cls (the object may be external: `app.config`), keyword names;
      - methods of a class with an external base class (framework overrides: Django `get`, `save`, ...)."""
    decl, ext = set(), set(dir(builtins)) | set(keyword.kwlist) | {"self", "cls"} | _BUILTIN_MEMBERS
    files = [os.path.join(r, f) for r, _, fs in os.walk(tree) for f in fs if f.endswith(".py")]
    mod_names = set()
    for p in files:
        rel = os.path.splitext(os.path.relpath(p, tree))[0]
        mod_names |= set(rel.replace(os.sep, "/").split("/"))
    local_roots = {os.path.relpath(p, tree).split(os.sep)[0].removesuffix(".py") for p in files}
    ext |= mod_names
    for p in files:
        try:
            mod = ast.parse(open(p, errors="replace").read())
        except SyntaxError:
            continue
        ext_roots = set()
        for node in ast.walk(mod):
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.split(".")[0] not in local_roots:
                        ext |= set(a.name.split(".")) | ({a.asname} if a.asname else set())
                        ext_roots.add(a.asname or a.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and (node.module or "").split(".")[0] not in local_roots:
                    ext |= set((node.module or "").split("."))
                    for a in node.names:
                        ext |= {a.name} | ({a.asname} if a.asname else set())
                        ext_roots.add(a.asname or a.name)
                else:  # local module path segments must resolve
                    ext |= set((node.module or "").split("."))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                decl.add(node.name)
            elif isinstance(node, ast.arg):
                decl.add(node.arg)
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                decl.add(node.id)
            elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
                if isinstance(node.value, (ast.List, ast.Tuple)):
                    ext |= {e.value for e in node.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
        for node in ast.walk(mod):
            if isinstance(node, ast.Attribute) and not (isinstance(node.value, ast.Name) and node.value.id in ("self", "cls")):
                ext.add(node.attr)  # attribute of an object whose type is unknown here (maybe external): keep it
            elif isinstance(node, ast.Call):
                for kw in node.keywords:
                    if kw.arg:
                        ext.add(kw.arg)  # keyword names must match the callee's parameters
            elif isinstance(node, ast.ClassDef) and any(_root_name(b) in ext_roots for b in node.bases):
                ext |= {f.name for f in node.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
    return {n for n in decl - ext if not (n.startswith("__") and n.endswith("__"))}


def rename_python(text: str, names: dict) -> str:
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return text
    lines = text.splitlines(keepends=True)
    out = [list(x) for x in lines]
    for t in reversed(toks):  # right to left, so earlier columns stay valid
        if t.type == tokenize.NAME and t.string in names and t.start[0] == t.end[0]:
            row, c0, c1 = t.start[0] - 1, t.start[1], t.end[1]
            out[row][c0:c1] = list(names[t.string])
    return "".join("".join(x) for x in out)


def _copy_tree(src: str, dst: str) -> None:
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst, symlinks=True, ignore=shutil.ignore_patterns(".git"))


def _write_renamed(p: str, text: str, new: str) -> None:
    if new.count("\n") != text.count("\n"):
        raise RuntimeError(f"renaming changed the line layout of {p}")
    with open(p, "w") as fh:
        fh.write(new)


def rename_tree(src: str, dst: str, lang: str, names: set) -> dict:
    """Python: copy `src` to `dst` with every name in `names` renamed in the source files; returns the mapping."""
    mapping = {n: new_name(n) for n in sorted(names)}
    _copy_tree(src, dst)
    for root, _, files in os.walk(dst):
        for f in files:
            if f.endswith(".py"):
                p = os.path.join(root, f)
                text = open(p, errors="replace").read()
                _write_renamed(p, text, rename_python(text, mapping))
    return mapping


def rename_tree_java(src: str, dst: str, occ: dict) -> dict:
    """Java: copy `src` to `dst` and rename the occurrences of java_occurrences(); returns the mapping."""
    _copy_tree(src, dst)
    renamed: set = set()
    for rel, rows in occ.items():
        p = os.path.join(dst, rel)
        if not os.path.isfile(p):
            continue
        text = open(p, errors="replace").read()
        new, r = rename_java(text, rows)
        renamed |= r
        _write_renamed(p, text, new)
    return {n: new_name(n) for n in sorted(renamed)}


# ------------------------------------------------------------------ helpers
def _case(cve: str) -> Case:
    from ..cli import load_cases
    from .configs import CASESETS

    files = sorted({f for v in CASESETS.values() for f in v})
    return {c.cve: c for c in load_cases(files)}[cve]


def _query(cve: str, run: str) -> str:
    q = os.path.join(config.case_dir(cve), "runs", run, "query", "Query.ql")
    if not os.path.isfile(q):
        raise FileNotFoundError(q)
    _ensure_pack(os.path.dirname(q), _case(cve).lang, f"g3-{run}-{cve}")
    return q


def _ensure_pack(qdir: str, lang: str, name: str) -> None:
    """The harvested query directory holds only .ql/.qll files: without qlpack.yml CodeQL cannot resolve the
    language library (every type unresolved). Write the same pack the method wrote, then install it."""
    import subprocess

    from ..lang import get as get_adapter
    from . import sarif as S

    if os.path.isfile(os.path.join(qdir, "qlpack.yml")):
        return
    name = "".join(ch if ch.isalnum() else "-" for ch in name.lower()).strip("-")
    with open(os.path.join(qdir, "qlpack.yml"), "w") as f:
        f.write(f"name: qlscout/{name}\nversion: 0.0.1\ndependencies:\n  {get_adapter(lang).pack}: \"*\"\n")
    subprocess.run([S.codeql_bin(), "pack", "install", qdir], capture_output=True, text=True, timeout=900)


def _build_db(case: Case, tree: str, db: str, threads: int) -> str:
    from ..codeql import CodeQL
    from ..lang import get as get_adapter

    ad = get_adapter(case.lang)
    cq = CodeQL(config.default_codeql(), os.path.join(os.path.dirname(db), "_cache"), threads=threads)
    cq.timeout = 3 * 3600
    env = {}
    from ..prepare import _has_javac

    if case.lang == "java" and not _has_javac():
        jdk = cq.bundled_jdk()
        if jdk:  # build-mode=none still needs a JDK (same fallback as prepare.build_db)
            env = {"JAVA_HOME": jdk, "PATH": os.path.join(jdk, "bin") + os.pathsep + os.environ.get("PATH", "")}
    return cq.create_db(ad.codeql_language, tree, db, extra=ad.db_args(), env_extra=env)


def _analyze(db: str, query: str, out: str, threads: int) -> str:
    from . import sarif as S

    S.analyze(db, query, out, threads=threads, timeout=1800)
    return out


def _out(cve: str, run: str, exp: str) -> str:
    d = os.path.join(config.case_dir(cve), "runs", run, exp)
    os.makedirs(d, exist_ok=True)
    return d


# ------------------------------------------------------------------ experiments
def _queries(cve: str, runs: list[str]) -> dict:
    out = {}
    for r in runs:
        try:
            out[r] = _query(cve, r)
        except FileNotFoundError:
            log.warning("no query of %s for %s", r, cve)
    return out


def _orig_success(cve: str, run: str):
    p = os.path.join(config.case_dir(cve), "runs", run, "gt.json")
    return json.load(open(p)).get("Success") if os.path.isfile(p) else None


def _save(cve: str, run: str, exp: str, res: dict) -> None:
    with open(os.path.join(_out(cve, run, exp), "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)


def x2a(cve: str, runs: list[str] | str, threads: int = 2) -> dict:
    """Renaming invariance (M7) of the accepted queries of `runs` on `cve`: the renamed databases are built once
    and every query runs on them unchanged."""
    from ..eval import score_files
    from ..prepare import tree_dir
    from .gt import dbs, ensure_structure

    runs = [runs] if isinstance(runs, str) else list(runs)
    case, qs = _case(cve), _queries(cve, runs)
    if not qs:
        return {"cve": cve, "exp": "x2a", "status": "no-query"}
    meta = json.load(open(os.path.join(config.case_dir(cve), "prepared.json")))
    work = os.path.join(config.WORK, "_x2a", cve)
    rdb, n_renamed, mappings = {}, {}, {}
    for side in ("old", "new"):
        src = tree_dir(case, meta[side])
        if case.lang == "java":
            mappings[side] = rename_tree_java(src, os.path.join(work, f"tree_{side}"), java_occurrences(dbs(cve)[side], threads))
        else:
            mappings[side] = rename_tree(src, os.path.join(work, f"tree_{side}"), "python", python_names(src))
        n_renamed[side] = len(mappings[side])
        rdb[side] = _build_db(case, os.path.join(work, f"tree_{side}"), os.path.join(work, f"db_{side}"), threads)
    ensure_structure(case, threads)
    out = {}
    for run, q in qs.items():
        d = _out(cve, run, "x2a")
        for side in ("old", "new"):
            with open(os.path.join(d, f"mapping_{side}.json"), "w") as f:
                json.dump(mappings[side], f, indent=0, sort_keys=True)
        try:
            sar = {side: _analyze(rdb[side], q, os.path.join(d, f"{side}.sarif"), threads) for side in ("old", "new")}
            renamed = score_files(cve, sar["old"], sar["new"], case.lang)  # same files and lines: original structure
            orig = _orig_success(cve, run)
            res = {"cve": cve, "run": run, "exp": "x2a", "renamed_names": n_renamed, "orig_success": orig,
                   "renamed": renamed, "renamed_success": (renamed or {}).get("Success"),
                   "invariant": orig is not None and renamed is not None and orig == renamed.get("Success")}
        except Exception as e:  # noqa: BLE001 - e.g. a query that times out on the renamed database
            res = {"cve": cve, "run": run, "exp": "x2a", "error": str(e)[-800:]}
        _save(cve, run, "x2a", res)
        out[run] = res
    shutil.rmtree(work, ignore_errors=True)
    return {"cve": cve, "exp": "x2a", "runs": {r: {k: v for k, v in x.items() if k in ("invariant", "orig_success", "renamed_success", "error")} for r, x in out.items()}}


def _git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()


def releases_after_fix(case: Case, min_days: int = 180) -> tuple[str | None, str | None, int | None]:
    """(near, far, days): the earliest tag containing the last fix commit (the revert base of M8a) and the first such
    tag created at least `min_days` after the fix (M8b; the latest one if none is that old), with its age in days."""
    from ..prepare import ensure_repo

    repo = ensure_repo(case)
    fix = [c for c in case.fix_commits if c][-1]
    rows = _git(repo, "for-each-ref", "--sort=creatordate", "--format=%(refname:short) %(creatordate:unix)",
                "--contains", fix, "refs/tags").splitlines()
    tags = [(r.split()[0], int(r.split()[1])) for r in rows if len(r.split()) == 2 and r.split()[1].isdigit()]
    if not tags:
        return None, None, None
    t0 = int(_git(repo, "show", "-s", "--format=%ct", fix))
    far = next((t for t in tags if t[1] - t0 >= min_days * 86400), tags[-1])
    return tags[0][0], far[0], (far[1] - t0) // 86400


def x2b(cve: str, runs: list[str] | str, threads: int = 2) -> dict:
    """M8a: the fix reverted (`git apply -R`) on the first release after the fix: does the query find the
    vulnerability again (only meaningful when the revert applied cleanly: `revert_clean`). M8b: on a release at least
    6 months after the fix: no alert in the ground-truth methods (`clean`), and the alerts outside the ground truth
    (new findings the query raises on later code). Reports are restricted to queries with orig_success at analysis."""
    from ..eval import fixed_locations, score_sarif
    from ..prepare import ensure_repo
    from . import sarif as S

    runs = [runs] if isinstance(runs, str) else list(runs)
    case, qs = _case(cve), _queries(cve, runs)
    if not qs:
        return {"cve": cve, "exp": "x2b", "status": "no-query"}
    near, far, age = releases_after_fix(case)
    if not near:
        for run in qs:
            _save(cve, run, "x2b", {"cve": cve, "run": run, "exp": "x2b", "status": "no-release-tag"})
        return {"cve": cve, "exp": "x2b", "status": "no-release-tag"}
    repo = ensure_repo(case)
    work = os.path.join(config.WORK, "_x2b", cve)
    gt = fixed_locations(cve, case.lang)
    dbs_, st, revert_clean = {}, {}, None
    for variant, tag in (("release", far), ("revert", near)):
        tree = os.path.join(work, f"tree_{variant}")
        shutil.rmtree(tree, ignore_errors=True)
        os.makedirs(tree)
        subprocess.run(f"git -C {repo} archive {tag} | tar -x -C {tree}", shell=True, check=True)
        if variant == "revert":
            patch = os.path.join(config.case_dir(cve), "diff.patch")
            p = subprocess.run(["git", "apply", "-R", "--whitespace=nowarn", patch], cwd=tree, capture_output=True, text=True)
            if p.returncode != 0:
                p = subprocess.run(["git", "apply", "-R", "--reject", "--whitespace=nowarn", patch], cwd=tree,
                                   capture_output=True, text=True)
            revert_clean = p.returncode == 0
        dbs_[variant] = _build_db(case, tree, os.path.join(work, f"db_{variant}"), threads)
        st[variant] = S.structure(cve, f"x2b_{variant}", dbs_[variant], case.lang, threads=threads)
    out = {}
    for run, q in qs.items():
        d = _out(cve, run, "x2b")
        res: dict = {"cve": cve, "run": run, "exp": "x2b", "tag": near, "release_tag": far, "release_age_days": age,
                     "revert_clean": revert_clean, "orig_success": _orig_success(cve, run)}
        try:
            for variant in ("release", "revert"):
                sp = _analyze(dbs_[variant], q, os.path.join(d, f"{variant}.sarif"), threads)
                res[variant] = score_sarif(cve, json.load(open(sp)), st[variant], gt)
            rel = res["release"]
            res["clean"] = not rel.get("recall_method")  # no alert in the GT methods of the later release
            res["release_alerts"] = rel.get("num_results", 0)
            res["release_alerts_outside_gt"] = rel.get("num_results", 0) - rel.get("tp_results_file", 0)
            res["regression_caught"] = bool(res["revert"].get("recall_method"))
        except Exception as e:  # noqa: BLE001
            res["error"] = str(e)[-800:]
        _save(cve, run, "x2b", res)
        out[run] = {k: res.get(k) for k in ("clean", "regression_caught", "revert_clean", "release_alerts",
                                            "release_alerts_outside_gt", "orig_success", "error")}
    shutil.rmtree(work, ignore_errors=True)
    return {"cve": cve, "exp": "x2b", "tag": near, "release_tag": far, "release_age_days": age, "runs": out}


def x2c_target(target: str, sources: list[tuple[str, str]], threads: int = 2) -> dict:
    """Cross-project variants (M8c), grouped by target: the vulnerable database of `target` is opened once and the
    accepted query of every (source cve, run) of the same CWE runs on it. Results go to the source run directory,
    one file per target (runs/<run>/x2c/<target>.json)."""
    from ..eval import fixed_locations, score_sarif
    from .gt import dbs
    from .sarif import structure, structure_cached

    tc = _case(target)
    structure(target, "old", dbs(target)["old"], tc.lang, threads=threads)
    gt = fixed_locations(target, tc.lang)
    out = []
    for src, run in sources:
        if src == target:
            continue
        try:
            q = _query(src, run)
            d = _out(src, run, "x2c")
            sp = _analyze(dbs(target)["old"], q, os.path.join(d, f"{target}.sarif"), threads)
            sc = score_sarif(target, json.load(open(sp)), structure_cached(target, "old"), gt)
            row = {"source": src, "run": run, "target": target, "hit_method": bool(sc.get("recall_method")),
                   "alerts": sc.get("num_results"), "score": sc}
        except Exception as e:  # noqa: BLE001
            row = {"source": src, "run": run, "target": target, "error": str(e)[-500:]}
        with open(os.path.join(_out(src, run, "x2c"), f"{target}.json"), "w") as f:
            json.dump(row, f, indent=1, default=str)
        out.append({k: v for k, v in row.items() if k != "score"})
    return {"target": target, "exp": "x2c", "rows": out}


def cross_targets(cve: str, cases: list[Case]) -> list[str]:
    """Cases of the same CWE from other repositories."""
    me = next(c for c in cases if c.cve == cve)
    return [c.cve for c in cases if c.cwe == me.cwe and c.slug != me.slug]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", choices=["x2a", "x2b", "x2c"])
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--cve", nargs="+", required=True, help="x2c: the TARGET cases")
    ap.add_argument("--sources", nargs="*", default=[], help="x2c: CVE:run pairs whose queries run on the targets")
    ap.add_argument("--threads", type=int, default=2)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    for cve in a.cve:
        try:
            if a.exp == "x2a":
                r = x2a(cve, a.runs, a.threads)
            elif a.exp == "x2b":
                r = x2b(cve, a.runs, a.threads)
            else:
                r = x2c_target(cve, [tuple(x.split(":", 1)) for x in a.sources], a.threads)
            log.info("%s %s: %s", a.exp, cve, r)
        except Exception as e:  # noqa: BLE001
            log.error("%s %s failed: %s", a.exp, cve, e)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
