from __future__ import annotations

import argparse
import csv
import os
import re

from .. import config

OUT = os.path.join(config.PKG, "experiments", "data", "gt_python.csv")
FIELDS = ["cve_id", "file", "class", "method", "side", "line", "reviewed", "reviewer"]
_HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def changed_lines(diff: str) -> dict:
    """{(side, file): [line, ...]} of the changed, non-blank, non-comment lines of a unified diff."""
    out: dict = {}
    old_f = new_f = None
    o = n = 0
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            old_f = new_f = None
            continue
        if line.startswith("--- "):
            old_f = None if line[4:].strip() == "/dev/null" else line[4:].strip()[2:]
            continue
        if line.startswith("+++ "):
            new_f = None if line[4:].strip() == "/dev/null" else line[4:].strip()[2:]
            continue
        m = _HUNK.match(line)
        if m:
            o, n = int(m.group(1)), int(m.group(2))
            continue
        if not line or line.startswith("\\"):
            continue
        tag, body = line[0], line[1:].strip()
        meaningful = bool(body) and not body.startswith("#")
        imp = body.startswith(("import ", "from ")) and " import " in body + " " or body.startswith("import ")
        if tag == "-":
            if meaningful and old_f:
                out.setdefault(("old", old_f), []).append((o, imp))
            o += 1
        elif tag == "+":
            if meaningful and new_f:
                out.setdefault(("new", new_f), []).append((n, imp))
            n += 1
        elif tag == " ":
            o += 1
            n += 1
    return out


VERSION_FILES = ("__version__.py", "_version.py", "version.py", "__about__.py")


def _is_test(path: str, ad) -> bool:
    """Test code, as the Java GT drops it: the adapter's rule, test modules, and any directory named like a test."""
    base = os.path.basename(path)
    if ad.is_test_path(path) or base in ("tests.py", "test.py", "conftest.py"):
        return True
    if base.startswith("test_") or base.endswith(("_test.py", "_tests.py")):
        return True
    return any("test" in d.lower() for d in path.split("/")[:-1])


def build(cve: str) -> list[dict]:
    from ..eval import _Index
    from ..lang import get as get_adapter
    from .sarif import structure_cached

    ad = get_adapter("python")
    diff = open(os.path.join(config.case_dir(cve), "diff.patch"), errors="replace").read()
    idx = {s: _Index(structure_cached(cve, s)) for s in ("old", "new")}
    rows: dict = {}
    for (side, f), lines in sorted(changed_lines(diff).items()):
        if not f.endswith(".py") or _is_test(f, ad):
            continue
        for ln, imp in lines:
            m = idx[side].enclosing("methods", f, ln)
            if m is None and (imp or os.path.basename(f) in VERSION_FILES):
                continue  # module-level import lines and version bumps are not the fixed code
            c = idx[side].enclosing("classes", f, ln) if m is not None else None
            key = (f, c or "", m or "")
            if key not in rows or (side == "old" and rows[key]["side"] == "new"):
                rows[key] = {"cve_id": cve, "file": f, "class": c or "", "method": m or "", "side": side, "line": ln,
                             "reviewed": "y", "reviewer": "ast-rule"}
    # module-level rows only for a fix that changes no method at all (e.g. a module-level allow/deny table); next to
    # method changes they are docstrings, version strings or wiring, not the fixed code
    if any(k[2] for k in rows):
        return [r for k, r in sorted(rows.items()) if k[2]]
    return [r for _, r in sorted(rows.items())]


def main(argv=None) -> int:
    from ..cli import load_cases

    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    old = {}
    if os.path.isfile(OUT):
        for r in csv.DictReader(open(OUT)):
            old.setdefault(r["cve_id"], set()).add((r["file"], r["class"], r["method"]))
    allrows, stats = [], {"cases": 0, "rows": 0, "same": 0, "added": 0, "dropped": 0, "file_only": 0}
    for c in load_cases(["test_python.json"]):
        rows = build(c.cve)
        stats["cases"] += 1
        stats["rows"] += len(rows)
        new = {(r["file"], r["class"], r["method"]) for r in rows}
        prev = {k for k in old.get(c.cve, set())}
        stats["same"] += len(new & prev)
        stats["added"] += len(new - prev)
        stats["dropped"] += len(prev - new)
        stats["file_only"] += sum(1 for r in rows if not r["method"])
        if not rows:
            print("NO GT ROW", c.cve)
        allrows += rows
    print(stats)
    if a.write:
        with open(OUT, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(allrows)
        print("written", OUT, len(allrows), "rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
