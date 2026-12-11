"""Build the small reproduction package (maintainers only).

Input: a work directory where the five cases of `repro/cases.json` were prepared and run with this code, e.g.

    export QLSCOUT_WORK=/tmp/qlscout-repro/work
    python -m qlscout prepare --cases repro/cases.json
    python -m qlscout run --cases repro/cases.json --no-llm
    python repro/make_package.py --work $QLSCOUT_WORK --out ../dist/qlscout-repro.tar.gz

Output:
  * the archive: for each case its inputs (case.json, delta.json, diff.patch, facts/, prepared.json with database
    paths relative to the work directory) and its two CodeQL databases (without query caches and logs);
  * `repro/expected.json`: the outcome of the deterministic run of each case (status, CodeQL runs, query hash), the
    reference that `install.py --check` compares a new run against;
  * `repro/SHA256SUMS`: the checksum of the archive.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASE_FILES = ("case.json", "delta.json", "diff.patch")
DB_SKIP = {"results", "log"}  # query result caches and logs; rebuilt on demand


def _query_hash(run_dir: str) -> str:
    q = os.path.join(run_dir, "query", "Query.ql")
    return hashlib.sha256(open(q, "rb").read()).hexdigest()[:16] if os.path.isfile(q) else ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, help="QLSCOUT_WORK of the prepared and finished runs")
    ap.add_argument("--out", required=True, help="archive to write (.tar.gz)")
    ap.add_argument("--run", default="", help="run name used for the deterministic runs (QLSCOUT_RUN), if any")
    args = ap.parse_args(argv)
    work = os.path.abspath(args.work)
    cases = json.load(open(os.path.join(HERE, "cases.json")))
    expected = {}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with tarfile.open(args.out, "w:gz") as tar:
        for c in cases:
            cve = c["cve"]
            cdir = os.path.join(work, cve)
            meta = json.load(open(os.path.join(cdir, "prepared.json")))
            rel = dict(meta)
            for side in ("old", "new"):
                db = meta[f"db_{side}"]
                rel[f"db_{side}"] = os.path.relpath(db, work)
                for root, dirs, files in os.walk(db):
                    dirs[:] = [d for d in dirs if not (root == db and d in DB_SKIP)]
                    for f in files:
                        p = os.path.join(root, f)
                        tar.add(p, arcname=os.path.relpath(p, work), recursive=False)
            for f in CASE_FILES:
                tar.add(os.path.join(cdir, f), arcname=f"{cve}/{f}")
            if os.path.isdir(os.path.join(cdir, "facts")):
                tar.add(os.path.join(cdir, "facts"), arcname=f"{cve}/facts")
            data = json.dumps(rel, indent=2).encode()
            info = tarfile.TarInfo(f"{cve}/prepared.json")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
            run_dir = os.path.join(cdir, "runs", args.run) if args.run else cdir
            res = json.load(open(os.path.join(run_dir, "result.json")))
            expected[cve] = {"lang": c["lang"], "cwe": c.get("cwe", ""), "status": res.get("status"),
                             "codeql_runs": res.get("codeql_runs"), "query_sha256_16": _query_hash(run_dir)}
    json.dump(expected, open(os.path.join(HERE, "expected.json"), "w"), indent=2)
    digest = hashlib.sha256(open(args.out, "rb").read()).hexdigest()
    open(os.path.join(HERE, "SHA256SUMS"), "w").write(f"{digest}  {os.path.basename(args.out)}\n")
    print(json.dumps(expected, indent=1))
    print(f"{args.out}: {os.path.getsize(args.out) / 1e6:.1f} MB, sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
