"""Overlap between the Java ground truth (CWE-Bench-Java fix_info.csv) and the changed region of QLScout.

For each CVE of D-QLC (code/qlscout/cases/test_qlc.json) the changed region is rebuilt exactly as
qlscout.prepare does it:
  * P+ = latest fix commit by committer date; P- = buggy_commit, or the parent of the earliest fix commit;
  * the diff P-..P+ restricted to files that the fix commits themselves change, that are Java source files and
    are not test paths (same adapter as the tool: qlscout.lang.get("java"));
  * changed lines parsed with qlscout.diff.parse (removed + insertion anchors on the old side,
    added + deletion anchors on the new side).
Files are fetched one by one through the GitHub API (gh CLI) and diffed locally with `git diff --no-index -U3`,
which gives the same hunks as `git diff -U3 P- P+ -- file`.

A labelled method is counted in the changed region when its file is a kept file and its line span
[method_start, method_end] intersects the changed lines of that file on either side. QLScout's region is the set of
callables changed on either side, so this is a line-span proxy for that membership.

Usage (from the repository root):
    python Evidence/scripts/gt_overlap_java.py --qlcoder ../qlcoder --out Evidence/data
Requires an authenticated `gh` CLI (public repositories only). API responses are cached in --cache.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "code"))
from qlscout import diff as diffmod  # noqa: E402
from qlscout.lang import get as get_adapter  # noqa: E402

JAVA = get_adapter("java")


class GH:
    def __init__(self, cache: str):
        self.cache = cache
        os.makedirs(cache, exist_ok=True)

    def get(self, path: str, raw: bool = False, paginate: bool = False):
        key = hashlib.sha256(f"{path}|{raw}|{paginate}".encode()).hexdigest()
        f = os.path.join(self.cache, key)
        if os.path.isfile(f):
            data = open(f, "rb").read()
        else:
            cmd = ["gh", "api", path]
            if raw:
                cmd += ["-H", "Accept: application/vnd.github.raw"]
            if paginate:
                cmd += ["--paginate"]
            p = subprocess.run(cmd, capture_output=True, timeout=600)
            if p.returncode != 0:
                msg = p.stderr.decode("utf-8", "replace") + p.stdout.decode("utf-8", "replace")
                if "404" in msg or "Not Found" in msg:
                    data = b"\x00NOTFOUND"
                else:
                    raise RuntimeError(f"gh api {path}: {msg.strip()[-400:]}")
            else:
                data = p.stdout
            with open(f + ".tmp", "wb") as w:
                w.write(data)
            os.replace(f + ".tmp", f)
        if data == b"\x00NOTFOUND":
            return None
        return data if raw else json.loads(data)


def commit(gh: GH, repo: str, sha: str) -> dict:
    """Commit metadata and the files it changes against its first parent."""
    pages = gh.get(f"repos/{repo}/commits/{sha}")  # lists at most 300 files; counted in the summary
    files = [f["filename"] for f in pages.get("files", [])]
    files += [f["previous_filename"] for f in pages.get("files", []) if f.get("previous_filename")]
    return {"truncated": len(pages.get("files", [])) >= 300, "sha": pages["sha"], "date": pages["commit"]["committer"]["date"],
            "parents": [p["sha"] for p in pages["parents"]], "files": set(files)}


def content(gh: GH, repo: str, path: str, sha: str) -> bytes | None:
    return gh.get(f"repos/{repo}/contents/{path}?ref={sha}", raw=True)


def local_diff(old: bytes | None, new: bytes | None, path: str) -> str:
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a"), os.path.join(d, "b")
        open(a, "wb").write(old or b"")
        open(b, "wb").write(new or b"")
        p = subprocess.run(["git", "diff", "--no-index", "-U3", a, b], capture_output=True)
        text = p.stdout.decode("utf-8", "replace")
    # make the headers carry the repository path, as `git diff P- P+` would
    out = []
    for line in text.splitlines():
        if line.startswith("--- "):
            line = "--- " + ("/dev/null" if old is None else "a/" + path)
        elif line.startswith("+++ "):
            line = "+++ " + ("/dev/null" if new is None else "b/" + path)
        out.append(line)
    return "\n".join(out) + "\n"


def changed_region(gh: GH, case: dict) -> dict:
    repo = case["repo"].rstrip("/").split("github.com/")[1].removesuffix(".git")
    fixes = [commit(gh, repo, c) for c in case["fix_commits"]]
    dated = sorted(fixes, key=lambda c: c["date"])
    new = dated[-1]["sha"]
    old = case.get("buggy_commit") or dated[0]["parents"][0]
    by_fix = set().union(*(c["files"] for c in fixes))
    cand = sorted(n for n in by_fix if JAVA.is_source_file(n) and not JAVA.is_test_path(n))
    deltas, files = [], []
    for path in cand:
        a, b = content(gh, repo, path, old), content(gh, repo, path, new)
        if a == b:  # not in `git diff --name-only P- P+`
            continue
        files.append(path)
        deltas += diffmod.parse(local_diff(a, b, path))
    return {"repo": repo, "old": old, "new": new, "files": files,
            "lines": {(d.path(s), s): d.lines(s) for d in deltas for s in ("old", "new") if d.path(s)}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--qlcoder", default=os.environ.get("QLCODER_DIR", os.path.join(ROOT, "..", "qlcoder")))
    ap.add_argument("--cases", default=os.path.join(ROOT, "code", "qlscout", "cases", "test_qlc.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "Evidence", "data"))
    ap.add_argument("--cache", default=os.path.expanduser("~/.cache/qlscout-gt-overlap"))
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()

    cases = json.load(open(args.cases))
    gt = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(args.qlcoder, "data", "fix_info.csv"))):
        gt[r["cve_id"]].append(r)
    gh = GH(args.cache)

    def run(case):
        try:
            return case["cve"], changed_region(gh, case), None
        except Exception as e:  # recorded, not hidden
            return case["cve"], None, str(e)

    with ThreadPoolExecutor(args.jobs) as ex:
        regions = list(ex.map(run, cases))

    os.makedirs(args.out, exist_ok=True)
    rows, per_case, errors = [], [], []
    for cve, reg, err in regions:
        if err:
            errors.append({"cve": cve, "error": err})
            continue
        fix_set = {c for c in next(x for x in cases if x["cve"] == cve)["fix_commits"]}
        labelled_files = set()
        n_in = n_span = 0
        for r in gt.get(cve, []):
            f = r["file"]
            labelled_files.add(f)
            in_file = f in reg["files"]
            has_span = bool(r["method_start"] and r["method_end"])
            hit = {}
            for side in ("old", "new"):
                ls = reg["lines"].get((f, side), set())
                hit[side] = has_span and any(int(r["method_start"]) <= x <= int(r["method_end"]) for x in ls)
            in_dv = in_file and (hit["old"] or hit["new"])
            n_span += has_span
            n_in += in_dv
            rows.append({"cve": cve, "file": f, "class": r["class"], "method": r["method"],
                         "method_start": r["method_start"], "method_end": r["method_end"],
                         "gt_commit_is_fix": r["commit"] in fix_set, "has_span": has_span,
                         "file_in_region": in_file, "span_hits_old": hit["old"], "span_hits_new": hit["new"],
                         "method_in_region": in_dv})
        per_case.append({"cve": cve, "repo": reg["repo"], "p_minus": reg["old"], "p_plus": reg["new"],
                         "region_files": len(reg["files"]),
                         "region_files_with_label": len(set(reg["files"]) & labelled_files),
                         "labels": len(gt.get(cve, [])), "labels_with_span": n_span, "labels_in_region": n_in})

    with open(os.path.join(args.out, "gt_overlap_java_rows.csv"), "w", newline="") as w:
        if rows:
            cw = csv.DictWriter(w, fieldnames=list(rows[0]))
            cw.writeheader()
            cw.writerows(rows)
    with open(os.path.join(args.out, "gt_overlap_java_cases.csv"), "w", newline="") as w:
        if per_case:
            cw = csv.DictWriter(w, fieldnames=list(per_case[0]))
            cw.writeheader()
            cw.writerows(per_case)

    span = [r for r in rows if r["has_span"]]
    summary = {
        "cases": len(cases), "cases_measured": len(per_case), "cases_failed": errors,
        "labels": len(rows),
        "labels_with_span": len(span),
        "labels_file_in_region": sum(r["file_in_region"] for r in rows),
        "labels_with_span_in_region": sum(r["method_in_region"] for r in span),
        "labels_span_hits_old": sum(r["span_hits_old"] for r in span),
        "labels_span_hits_new": sum(r["span_hits_new"] for r in span),
        "cases_all_labels_in_region": sum(c["labels_with_span"] > 0 and c["labels_in_region"] == c["labels_with_span"]
                                          for c in per_case),
        "cases_some_label_in_region": sum(c["labels_in_region"] > 0 for c in per_case),
        "cases_without_label": sum(c["labels"] == 0 for c in per_case),
        "region_files": sum(c["region_files"] for c in per_case),
        "region_files_with_label": sum(c["region_files_with_label"] for c in per_case),
    }
    json.dump(summary, open(os.path.join(args.out, "gt_overlap_java_summary.json"), "w"), indent=2)
    print(json.dumps({k: v for k, v in summary.items() if k != "cases_failed"}, indent=2))
    print(f"failed: {len(errors)}", file=sys.stderr)


if __name__ == "__main__":
    main()
