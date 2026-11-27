from __future__ import annotations

import argparse
import json
import sys


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="qlscout.experiments")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("datasets", help="build every D-* case file")
    fb = sub.add_parser("fetch-baselines", help="clone baseline repositories at pinned commits")
    fb.add_argument("names", nargs="*")
    sub.add_parser("published", help="check and export the published per-CVE results")
    tp = sub.add_parser("python-cases", help="select D-test-P from OSV PyPI (seeded)")
    tp.add_argument("--osv", default="", help="directory of OSV PyPI JSON files (downloaded when empty)")
    sub.add_parser("gt-python", help="ground-truth candidates of D-test-P for manual review (after stage A pull)")
    b = sub.add_parser("baseline", help="run one baseline runner on cases (inside a job)")
    b.add_argument("bid")
    b.add_argument("--cve", nargs="+", required=True)
    b.add_argument("--threads", type=int, default=2)
    j = sub.add_parser("job", help="execute a job spec (stage A: databases; stage B: runs)")
    j.add_argument("--spec", required=True)
    m = sub.add_parser("metrics", help="T2 rows of runs on a case set -> CSV")
    m.add_argument("--runs", nargs="+", required=True)
    m.add_argument("--set", default="test")
    c = sub.add_parser("compare", help="methods x metrics with McNemar/Holm against the first run")
    c.add_argument("--runs", nargs="+", required=True)
    c.add_argument("--set", default="test")
    pc = sub.add_parser("compare-published", help="Table 1c: a run vs published QLCoder/IRIS/CodeQL/Claude Code")
    pc.add_argument("--run", required=True)
    pc.add_argument("--set", default="test")
    args = ap.parse_args(argv)

    if args.cmd == "datasets":
        from .datasets import build

        print(json.dumps(build(), indent=1))
    elif args.cmd == "python-cases":
        import os

        from . import python_cases as P

        osv = args.osv or P.fetch_osv(os.path.join(P.DATA, "osv_pypi"))
        print(json.dumps(P.build(osv), indent=1))
    elif args.cmd == "gt-python":
        from ..cli import load_cases
        from . import python_cases as P

        print(P.gt_candidates([c.cve for c in load_cases(["test_python.json"])]))
    elif args.cmd == "fetch-baselines":
        from .baselines import fetch

        print(json.dumps(fetch(args.names or None), indent=1))
    elif args.cmd == "published":
        import os

        from . import published
        from .report import OUT
        from .sarif import write_csv

        print(published.check_success())
        write_csv(os.path.join(OUT, "published_long.csv"), published.table())
    elif args.cmd == "baseline":
        from ..cli import load_cases
        from .baselines import run
        from .configs import CASESETS

        files = sorted({f for v in CASESETS.values() for f in v})
        for case in {c.cve: c for c in load_cases(files)}.values():
            if case.cve in args.cve:
                r = run(args.bid, case, threads=args.threads)
                print(f"[{r.get('status')}] {args.bid} {case.cve}", flush=True)
    elif args.cmd == "job":
        from .job import main as job_main

        return job_main(args.spec)
    elif args.cmd in ("metrics", "compare"):
        from .report import compare

        for row in compare(args.runs, args.set):
            print(json.dumps(row, default=str))
    elif args.cmd == "compare-published":
        from .report import published_compare

        for row in published_compare(args.run, args.set):
            print(json.dumps(row, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
