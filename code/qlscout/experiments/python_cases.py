from __future__ import annotations

import csv
import json
import os
import random
import re
import urllib.request
import zipfile

from .. import config

DATA = os.path.join(config.PKG, "experiments", "data")
SEED = 2026
N = 50
MAX_PER_REPO = 2
MAX_FILES = 15
TAINT_CWES = {22, 23, 35, 73, 77, 78, 79, 80, 88, 89, 90, 91, 94, 95, 113, 116, 117, 502, 601, 611, 643, 776, 917, 918,
              943, 1236, 1336}
COMMIT = re.compile(r"https://github\.com/([^/]+)/([^/]+)/commit/([0-9a-f]{7,40})")


def _cwes(adv: dict) -> list[int]:
    ids = (adv.get("database_specific") or {}).get("cwe_ids") or []
    return [int(x.split("-")[1]) for x in ids if x.startswith("CWE-") and x.split("-")[1].isdigit()]


def _fix(adv: dict) -> tuple[str, list[str]] | None:
    """(repo URL, fix commits) from GIT ranges, else from commit references (one repository only)."""
    found: dict = {}
    for aff in adv.get("affected", []):
        for r in aff.get("ranges", []):
            if r.get("type") == "GIT" and "github.com" in (r.get("repo") or ""):
                repo = r["repo"].rstrip("/").removesuffix(".git")
                for e in r.get("events", []):
                    if e.get("fixed"):
                        found.setdefault(repo.lower(), (repo, []))[1].append(e["fixed"])
    if not found:
        for ref in adv.get("references", []):
            m = COMMIT.match(ref.get("url", ""))
            if m:
                repo = f"https://github.com/{m.group(1)}/{m.group(2)}"
                found.setdefault(repo.lower(), (repo, []))[1].append(m.group(3))
    if len(found) != 1:
        return None
    repo, commits = next(iter(found.values()))
    return repo, sorted(set(commits))


def candidates(osv_dir: str, exclude: set) -> list[dict]:
    out, seen = [], set()
    for f in sorted(os.listdir(osv_dir)):
        adv = json.load(open(os.path.join(osv_dir, f)))
        cves = [a for a in adv.get("aliases", []) + [adv.get("id", "")] if a.startswith("CVE-")]
        if not cves or adv.get("withdrawn"):
            continue
        cve = sorted(cves)[0]
        cw = [c for c in _cwes(adv) if c in TAINT_CWES]
        fx = _fix(adv)
        if not cw or not fx or cve in exclude or cve in seen:
            continue
        seen.add(cve)
        out.append({"cve": cve, "advisory_id": adv["id"], "repo": fx[0], "fix_commits": fx[1], "cwe": f"CWE-{cw[0]}",
                    "advisory": ((adv.get("summary") or "") + "\n" + (adv.get("details") or "")).strip()[:4000],
                    "published": (adv.get("published") or "")[:10]})
    return out


def _patch_files(repo: str, sha: str) -> list[str] | None:
    url = f"{repo}/commit/{sha}.patch"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "qlscout-dataset-builder"})
        text = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return None
    return sorted(set(re.findall(r"^diff --git a/(\S+) b/", text, flags=re.M)))


def _is_test(path: str) -> bool:
    p = path.lower()
    base = os.path.basename(p)
    return "/test" in "/" + p or base.startswith("test_") or base.endswith("_test.py") or "conftest" in base


def build(osv_dir: str, n: int = N, seed: int = SEED) -> dict:
    from ..cases.build import DEV_PYTHON

    exclude = {d["cve"] for d in DEV_PYTHON}
    pool = candidates(osv_dir, exclude)
    rng = random.Random(seed)
    rng.shuffle(pool)
    per_repo: dict = {}
    chosen, log = [], []
    for c in pool:
        if len(chosen) >= n:
            break
        key = c["repo"].lower()
        if per_repo.get(key, 0) >= MAX_PER_REPO:
            continue
        files = []
        ok = True
        for sha in c["fix_commits"]:
            fs = _patch_files(c["repo"], sha)
            if fs is None:
                ok = False
                break
            files += fs
        py = [f for f in files if f.endswith(".py") and not _is_test(f)]
        why = ("unreachable commit" if not ok else "too many files" if len(set(files)) > MAX_FILES
               else "no non-test Python change" if not py else "")
        log.append({"cve": c["cve"], "repo": c["repo"], "accepted": not why, "why": why, "files": len(set(files))})
        if why:
            continue
        per_repo[key] = per_repo.get(key, 0) + 1
        chosen.append({"cve": c["cve"], "lang": "python", "repo": c["repo"], "fix_commits": c["fix_commits"],
                       "buggy_commit": "", "cwe": c["cwe"], "advisory": c["advisory"], "split": "test",
                       "published": c["published"], "advisory_id": c["advisory_id"]})
    chosen.sort(key=lambda x: x["cve"])
    json.dump(chosen, open(os.path.join(config.CASES, "test_python.json"), "w"), indent=2)
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "test_python_selection.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["cve", "repo", "accepted", "why", "files"])
        w.writeheader()
        w.writerows(log)
    cw: dict = {}
    for c in chosen:
        cw[c["cwe"]] = cw.get(c["cwe"], 0) + 1
    return {"pool": len(pool), "examined": len(log), "chosen": len(chosen), "repos": len({c['repo'] for c in chosen}),
            "cwe": dict(sorted(cw.items(), key=lambda kv: -kv[1]))}


def fetch_osv(dest: str) -> str:
    os.makedirs(dest, exist_ok=True)
    z = os.path.join(dest, "all.zip")
    if not os.path.isfile(z):
        urllib.request.urlretrieve("https://osv-vulnerabilities.storage.googleapis.com/PyPI/all.zip", z)
    out = os.path.join(dest, "json")
    if not os.path.isdir(out):
        zipfile.ZipFile(z).extractall(out)
    return out


# ------------------------------------------------------------------ ground truth candidates (after stage A)
def gt_candidates(cves: list[str], out: str | None = None) -> str:
    """Functions changed by the fix, from delta.json and the structure tables of both databases -> CSV for review.

    Columns follow fix_info.csv (cve_id, file, class, method) plus side, lines and `reviewed` (empty until a person
    accepts the row with 'y' or rejects it with 'n'). Only reviewed 'y' rows are read by qlscout.eval.
    """
    from ..lang import get as get_adapter
    from .sarif import structure_cached

    ad = get_adapter("python")
    rows = []
    for cve in cves:
        cdir = config.case_dir(cve)
        if not os.path.isfile(os.path.join(cdir, "delta.json")):
            continue
        st = {s: structure_cached(cve, s) for s in ("old", "new")}
        seen = set()
        for d in json.load(open(os.path.join(cdir, "delta.json"))):
            for side, path, lines in (("old", d["old_path"], d["removed"]), ("new", d["new_path"], d["added"])):
                if not path or ad.is_test_path(path):
                    continue
                for ln in lines:
                    fn = _enclosing(st[side]["methods"], path, ln)
                    cl = _enclosing(st[side]["classes"], path, ln) or ""
                    if fn and (path, cl, fn) not in seen:
                        seen.add((path, cl, fn))
                        rows.append({"cve_id": cve, "file": path, "class": cl, "method": fn, "side": side, "line": ln,
                                     "reviewed": ""})
    out = out or os.path.join(DATA, "gt_python.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["cve_id", "file", "class", "method", "side", "line", "reviewed"])
        w.writeheader()
        w.writerows(rows)
    return out


def fix_extents(cves: list[str]) -> dict:
    """Full extents of the functions and classes in the files a fix changed, in structure/{old,new}/*.csv.

    The stage-A Python location query selected `Function.getLocation()`, which covers only the `def`/`class` header,
    so a changed body line had no enclosing function. GT functions all lie in changed files, so it is enough to
    re-parse those files (at the vulnerable and the fixed commit) with `ast` and rewrite the end lines of their rows;
    rows of other files keep header-only extents and can never be GT methods.
    """
    import ast

    out = {}
    for cve in cves:
        cdir = config.case_dir(cve)
        prep, case = (os.path.join(cdir, f) for f in ("prepared.json", "case.json"))
        if not (os.path.isfile(prep) and os.path.isfile(case) and os.path.isfile(os.path.join(cdir, "delta.json"))):
            continue
        prep, case = json.load(open(prep)), json.load(open(case))
        repo = case["repo"].rstrip("/").removesuffix(".git").split("github.com/")[-1]
        delta = json.load(open(os.path.join(cdir, "delta.json")))
        n = 0
        for side, key in (("old", "old_path"), ("new", "new_path")):
            files = sorted({d[key] for d in delta if d.get(key) and d[key].endswith(".py")})
            spans = {"classes": {}, "methods": {}}
            for path in files:
                url = f"https://raw.githubusercontent.com/{repo}/{prep[side]}/{path}"
                try:
                    tree = ast.parse(urllib.request.urlopen(url, timeout=60).read())
                except Exception:  # noqa: BLE001 - missing file or syntax error: keep the database rows
                    continue
                for node in ast.walk(tree):
                    kind = "classes" if isinstance(node, ast.ClassDef) else "methods" if isinstance(
                        node, (ast.FunctionDef, ast.AsyncFunctionDef)) else None
                    if kind:
                        spans[kind][(node.name, path, node.lineno)] = node.end_lineno
            for kind, ends in spans.items():
                f = os.path.join(cdir, "structure", side, f"{kind}.csv")
                if not ends or not os.path.isfile(f):
                    continue
                rows = list(csv.DictReader(open(f)))
                have = set()
                for r in rows:
                    k = (r["name"], r["file"], int(r["start_line"] or 0))
                    if k in ends:
                        r["end_line"] = str(ends[k]); have.add(k); n += 1
                for (name, path, a), b in ends.items():  # functions the database did not list (rare)
                    if (name, path, a) not in have:
                        rows.append({"name": name, "file": path, "start_line": str(a), "end_line": str(b)}); n += 1
                with open(f, "w", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=["name", "file", "start_line", "end_line"], quoting=csv.QUOTE_ALL)
                    w.writeheader(); w.writerows(rows)
        out[cve] = n
    return out


def _enclosing(spans: list, path: str, line: int) -> str | None:
    best = None
    for name, file, a, b in spans:
        if file == path and a <= line <= b and (best is None or a > best[0]):
            best = (a, name)
    return best[1] if best else None
