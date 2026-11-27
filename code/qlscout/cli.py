from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor

from . import config
from .codeql import CodeQL
from .model import Case


def load_cases(paths: list[str], only: list[str] | None = None) -> list[Case]:
    out = []
    for p in paths:
        if not os.path.isabs(p) and not os.path.exists(p):
            p = os.path.join(config.CASES, p)
        for d in json.load(open(p)):
            if not only or d["cve"] in only:
                out.append(Case.from_dict(d))
    return out


def make_codeql(args) -> CodeQL:
    # QLSCOUT_CACHE isolates the result cache of one configuration (cache hits are not counted as runs)
    return CodeQL(args.codeql or config.default_codeql(), os.environ.get("QLSCOUT_CACHE") or os.path.join(config.WORK, "_cache"),
                  threads=args.threads, ram=args.ram)


def cmd_prepare(args) -> int:
    from .prepare import prepare

    cases = load_cases(args.cases, args.cve)

    def one(c: Case):
        try:
            m = prepare(c, make_codeql(args), build=not args.no_db, rediff=args.rediff)
            print(f"[ok] {c.cve} files={m['files']} old={m['old'][:10]} new={m['new'][:10]}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[fail] {c.cve}: {e}", flush=True)
            traceback.print_exc()

    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        list(ex.map(one, cases))
    return 0


def cmd_run(args) -> int:
    from .params import SearchParams
    from .search import run_case

    config.load_dotenv()
    params = SearchParams.load(args.params, args.set)
    if args.no_llm:
        params.llm = False
    if args.fresh:
        params.resume = False
    for c in load_cases(args.cases, args.cve):
        try:
            res = run_case(c, make_codeql(args), params)
            print(f"[{res['status']}] {c.cve}: {res.get('summary', '')}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[error] {c.cve}: {e}", flush=True)
            traceback.print_exc()
    return 0


def cmd_learn(args) -> int:
    """Librarian: promote LLM-proposed atoms used by ACCEPTED solutions of DEV cases into knowledge/learned/."""
    import datetime

    from .model import Atom, Space
    from .space import learned_path

    added = 0
    for c in load_cases(args.cases):
        if c.split != "dev":
            continue
        cdir = config.run_dir(c.cve)
        rp = os.path.join(cdir, "result.json")
        if not os.path.isfile(rp):
            continue
        res = json.load(open(rp))
        sol = res.get("solution")
        if res.get("status") != "accepted" or not sol:
            continue
        space = Space.from_json(json.load(open(os.path.join(cdir, "space.json"))))
        path = learned_path(c.lang)
        store = json.load(open(path)) if os.path.isfile(path) else {"_doc": "Atoms promoted from accepted dev solutions.", "atoms": []}
        known = {json.dumps([e["slot"], e["form"], e["params"]], sort_keys=True) for e in store["atoms"]}
        for aid in sol["ids"]["S"] + sol["ids"]["K"]:
            a: Atom = space.atoms[aid]
            if not a.origin.startswith("llm:"):
                continue
            key = json.dumps([a.slot, a.form, a.params], sort_keys=True)
            if key in known:
                continue
            store["atoms"].append({"slot": a.slot, "form": a.form, "params": a.params, "classes": res.get("classes", []),
                                   "from": c.cve, "note": a.note, "date": datetime.date.today().isoformat()})
            known.add(key)
            added += 1
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(store, open(path, "w"), indent=1)
    print(f"learned atoms added: {added}")
    return 0


def cmd_learn_priors(args) -> int:
    """Pool the operator-family statistics of DEV runs into knowledge/priors/<lang>.json (Theorem 4 priors).

    Only the dev split is read; test cases are never used (information boundary, Proposition 7).
    """
    from .scheduler import priors_path

    pooled: dict = {}
    n_cases: dict = {}
    for c in load_cases(args.cases):
        if c.split != "dev":
            continue
        rp = os.path.join(config.run_dir(c.cve), "result.json")
        if not os.path.isfile(rp):
            continue
        st = json.load(open(rp)).get("stats") or {}
        if not st:
            continue
        lang = pooled.setdefault(c.lang, {})
        n_cases[c.lang] = n_cases.get(c.lang, 0) + 1
        for k, (r, n) in st.items():
            e = lang.setdefault(k, [0.0, 0])
            e[0] += r
            e[1] += n
    for lang, st in pooled.items():
        # Laplace smoothing towards 0.5 so that a family seen once is not ruled out
        rates = {k: round((r + 1) / (n + 2), 3) for k, (r, n) in st.items()}
        path = priors_path(lang)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump({"_doc": "Success rate of operator families per residual kind, pooled over dev runs (Laplace smoothed).",
                   "cases": n_cases[lang], "counts": st, "rates": rates}, open(path, "w"), indent=1)
        print(f"{lang}: {len(rates)} family/residual rates from {n_cases[lang]} dev runs -> {path}")
    if not pooled:
        print("no dev result with statistics found")
    return 0


def cmd_report(args) -> int:
    rows = []
    for c in load_cases(args.cases, args.cve):
        rp = os.path.join(config.run_dir(c.cve), "result.json")
        r = json.load(open(rp)) if os.path.isfile(rp) else {"status": "-"}
        sol = r.get("solution") or {}
        ver = sol.get("verified") or {}
        rows.append([c.cve, c.lang, r.get("status", "-"), "removal" if sol and not sol.get("b") else ("guard" if sol else ""),
                     str(r.get("codeql_runs", "")), str(r.get("seconds", "")), str(ver.get("E1_jaccard_old", "")),
                     (r.get("summary") or "")[:110]])
    head = ["cve", "lang", "status", "mechanism", "runs", "sec", "E1", "summary"]
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for row in rows:
        print("| " + " | ".join(row) + " |")
    n = len(rows)
    for st in ("accepted", "refused", "flagged"):
        print(f"{st}: {sum(r[2] == st for r in rows)}/{n}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="qlscout")
    ap.add_argument("--codeql", default="")
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--ram", type=int, default=0)
    ap.add_argument("--run", default="", help="run name: search state goes to work/qlscout/<CVE>/runs/<run>")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("prepare", help="clone, diff and build CodeQL databases")
    p.add_argument("--cases", nargs="+", default=["dev_java.json", "dev_python.json"])
    p.add_argument("--cve", nargs="*")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--no-db", action="store_true")
    p.add_argument("--rediff", action="store_true", help="recompute the diff of prepared cases (databases kept)")
    p.set_defaults(fn=cmd_prepare)

    r = sub.add_parser("run", help="search for a query")
    r.add_argument("--cases", nargs="+", default=["dev_java.json", "dev_python.json"])
    r.add_argument("--cve", nargs="*")
    r.add_argument("--params", default=None, help="parameter file (default: qlscout/params.json)")
    r.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override one parameter")
    r.add_argument("--no-llm", action="store_true", help="same as --set llm=false")
    r.add_argument("--fresh", action="store_true", help="same as --set resume=false")
    r.set_defaults(fn=cmd_run)

    le = sub.add_parser("learn", help="promote LLM-proposed atoms of accepted dev solutions into the knowledge")
    le.add_argument("--cases", nargs="+", default=["dev_java.json", "dev_python.json"])
    le.set_defaults(fn=cmd_learn)

    lp = sub.add_parser("learn-priors", help="pool operator-family statistics of dev runs into knowledge/priors")
    lp.add_argument("--cases", nargs="+", default=["dev_java.json", "dev_python.json"])
    lp.set_defaults(fn=cmd_learn_priors)

    rp = sub.add_parser("report", help="summary table of results")
    rp.add_argument("--cases", nargs="+", default=["dev_java.json", "dev_python.json"])
    rp.add_argument("--cve", nargs="*")
    rp.set_defaults(fn=cmd_report)

    args = ap.parse_args(argv)
    if args.run:
        config.RUN = args.run
    return args.fn(args)
