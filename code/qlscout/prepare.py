from __future__ import annotations

import json
import os
import shutil
import subprocess
import tarfile
import io

from . import config, diff as diffmod
from .codeql import CodeQL
from .lang import get as get_adapter
from .model import Case


def _git(repo_dir: str, *args: str, check: bool = True, text: bool = True) -> subprocess.CompletedProcess:
    p = subprocess.run(["git", "-C", repo_dir, *args], capture_output=True, text=text, timeout=3600)
    if check and p.returncode != 0:
        err = p.stderr if text else p.stderr.decode("utf-8", "replace")
        raise RuntimeError(f"git {' '.join(args[:2])}: {err.strip()[-1500:]}")
    return p


def repo_dir(case: Case) -> str:
    return os.path.join(config.WORK, "_repos", case.slug)


def tree_dir(case: Case, sha: str) -> str:
    return os.path.join(config.WORK, "_trees", case.slug, sha[:12])


def ensure_repo(case: Case) -> str:
    d = repo_dir(case)
    if not os.path.isdir(d):
        os.makedirs(os.path.dirname(d), exist_ok=True)
        subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout", case.repo, d], check=True,
                       capture_output=True, timeout=3600)
    for sha in case.fix_commits + ([case.buggy_commit] if case.buggy_commit else []):
        if _git(d, "cat-file", "-e", sha + "^{commit}", check=False).returncode != 0:
            _git(d, "fetch", "--filter=blob:none", "origin", sha, check=False)
    return d


def resolve_commits(case: Case, d: str) -> tuple[str, str]:
    """(P-, P+): P+ is the latest fix commit; P- is the given buggy commit or the parent of the earliest fix commit."""
    fixes = [_git(d, "rev-parse", c).stdout.strip() for c in case.fix_commits]
    dated = sorted(fixes, key=lambda c: int(_git(d, "show", "-s", "--format=%ct", c).stdout.strip()))
    new = dated[-1]
    old = case.buggy_commit and _git(d, "rev-parse", case.buggy_commit).stdout.strip()
    if not old:
        if _git(d, "rev-parse", "--verify", "--quiet", dated[0] + "^", check=False).returncode != 0:
            _git(d, "fetch", "--filter=blob:none", "--deepen=2", "origin", dated[0], check=False)  # shallow clones
        old = _git(d, "rev-parse", dated[0] + "^").stdout.strip()
    return old, new


def export_tree(d: str, sha: str, slug: str) -> str:
    out = os.path.join(config.WORK, "_trees", slug, sha[:12])  # same layout as tree_dir()
    if os.path.isdir(out) and os.listdir(out):
        return out
    tmp = out + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    data = _git(d, "archive", "--format=tar", sha, text=False).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        tf.extractall(tmp, filter="data")
    os.replace(tmp, out)
    return out


def make_diff(case: Case, d: str, old: str, new: str) -> tuple[str, list]:
    """Diff P- .. P+ (line numbers match both databases), restricted to source files that the FIX commits
    themselves change; files touched only by unrelated commits in between are dropped."""
    ad = get_adapter(case.lang)
    names = _git(d, "diff", "--name-only", old, new).stdout.split()
    by_fix = set()
    for c in case.fix_commits:
        # against the first parent, so that merge commits list their changes too
        by_fix.update(_git(d, "diff", "--name-only", c + "^1", c).stdout.split())
    keep = [n for n in names if n in by_fix and ad.is_source_file(n) and not ad.is_test_path(n)]
    text = _git(d, "diff", "-U3", old, new, "--", *keep).stdout if keep else ""
    return text, diffmod.parse(text)


def db_path(case: Case, sha: str) -> str:
    return os.path.join(config.WORK, "_dbs", case.lang, f"{case.slug}@{sha[:12]}")


def build_db(cq: CodeQL, case: Case, tree: str, sha: str) -> str:
    ad = get_adapter(case.lang)
    env = {}
    if case.lang == "java" and not _has_javac():
        jdk = cq.bundled_jdk()
        if jdk:  # build-mode=none still needs a JDK; fall back to the one shipped with the CodeQL bundle
            env = {"JAVA_HOME": jdk, "PATH": os.path.join(jdk, "bin") + os.pathsep + os.environ.get("PATH", "")}
    return cq.create_db(ad.codeql_language, tree, db_path(case, sha), ad.db_args(), env)


def _has_javac() -> bool:
    home = os.environ.get("JAVA_HOME")
    if home and os.path.isfile(os.path.join(home, "bin", "javac")):
        return True
    try:
        return subprocess.run(["javac", "-version"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def prepare(case: Case, cq: CodeQL, build: bool = True, rediff: bool = False) -> dict:
    cdir = config.case_dir(case.cve)
    os.makedirs(cdir, exist_ok=True)
    meta_path = os.path.join(cdir, "prepared.json")
    meta = json.load(open(meta_path)) if os.path.isfile(meta_path) else None
    case_path = os.path.join(cdir, "case.json")
    prev = meta.get("fix_commits") if meta else None
    if meta and prev is None and os.path.isfile(case_path):
        prev = json.load(open(case_path)).get("fix_commits")
    prev_buggy = json.load(open(case_path)).get("buggy_commit", "") if meta and os.path.isfile(case_path) else None
    if meta and prev_buggy is not None and prev_buggy != (case.buggy_commit or ""):
        meta = None  # the vulnerable commit changed (e.g. the benchmark's buggy_commit_id is now used)
    if meta and prev is not None and prev != case.fix_commits:
        meta = None  # the case definition changed: resolve commits and build again
    if meta:
        if rediff:  # recompute the diff only; databases are keyed by commit and stay valid
            d = ensure_repo(case)
            text, deltas = make_diff(case, d, meta["old"], meta["new"])
            _write_diff(cdir, text, deltas)
            meta["files"] = len(deltas)
            json.dump(meta, open(meta_path, "w"), indent=2)
            return meta
        if not build or all(os.path.isfile(os.path.join(meta.get(f"db_{s}", ""), "codeql-database.yml")) for s in ("old", "new")):
            return meta
    json.dump(case.to_dict(), open(os.path.join(cdir, "case.json"), "w"), indent=2)
    d = ensure_repo(case)
    old, new = resolve_commits(case, d)
    text, deltas = make_diff(case, d, old, new)
    _write_diff(cdir, text, deltas)
    meta = {"cve": case.cve, "fix_commits": case.fix_commits, "old": old, "new": new, "files": len(deltas)}
    if build:
        for side, sha in (("old", old), ("new", new)):
            tree = export_tree(d, sha, case.slug)
            meta[f"db_{side}"] = build_db(cq, case, tree, sha)
    json.dump(meta, open(meta_path, "w"), indent=2)
    return meta


def _write_diff(cdir: str, text: str, deltas: list) -> None:
    open(os.path.join(cdir, "diff.patch"), "w").write(text)
    json.dump([{"old_path": f.old_path, "new_path": f.new_path, "removed": sorted(f.removed), "added": sorted(f.added)}
               for f in deltas], open(os.path.join(cdir, "delta.json"), "w"), indent=1)


def load_deltas(cve: str) -> list:
    rows = json.load(open(os.path.join(config.case_dir(cve), "delta.json")))
    out = []
    for r in rows:
        f = diffmod.FileDelta(r["old_path"], r["new_path"], set(r["removed"]), set(r["added"]))
        out.append(f)
    # anchors are recomputed from the stored patch so both sides see insertions/deletions
    text = open(os.path.join(config.case_dir(cve), "diff.patch")).read()
    return diffmod.parse(text) if text else out
