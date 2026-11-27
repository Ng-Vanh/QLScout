from __future__ import annotations

import json
import os

from .. import config
from ..model import Case
from . import sarif as S


def dbs(cve: str) -> dict:
    meta = json.load(open(os.path.join(config.case_dir(cve), "prepared.json")))
    return {"old": meta["db_old"], "new": meta["db_new"]}


def run_query_both(case: Case, query: str, out_dir: str, threads: int = 0, timeout: int = 3600,
                   cwe_filter: bool = False) -> dict:
    """SARIF of `query` (file, pack or suite) on both versions: {'old': path, 'new': path}. Cached by path."""
    out = {}
    for side, db in dbs(case.cve).items():
        p = os.path.join(out_dir, f"{side}.sarif")
        if not os.path.isfile(p):
            data = S.analyze(db, query, p + ".tmp", threads=threads, timeout=timeout)
            if cwe_filter:
                json.dump(data, open(p.replace(".sarif", ".all.sarif"), "w"))
                data = S.filter_cwe(data, case.cwe)
            json.dump(data, open(p, "w"))
            os.remove(p + ".tmp")
        out[side] = p
    return out


def ensure_structure(case: Case, threads: int = 0) -> None:
    for side, db in dbs(case.cve).items():
        S.structure(case.cve, side, db, case.lang, threads=threads)


def score(case: Case, sarifs: dict) -> dict | None:
    from ..eval import score_files

    return score_files(case.cve, sarifs["old"], sarifs.get("new"), case.lang)


def score_run_case(case: Case, threads: int = 0) -> dict | None:
    """T1 for the final query of the current run (config.RUN). Writes runs/<run>/<CVE>/gt.json."""
    rdir = config.run_dir(case.cve)
    q = os.path.join(rdir, "query", "Query.ql")
    res_p = os.path.join(rdir, "result.json")
    res = json.load(open(res_p)) if os.path.isfile(res_p) else {}
    if not os.path.isfile(q) or res.get("status") != "accepted":
        return None
    ensure_structure(case, threads)
    # the SARIF files are always kept, so that a case is scored later once its ground truth exists (D-test-P)
    out = score(case, run_query_both(case, q, os.path.join(rdir, "gt"), threads))
    if out is not None:
        json.dump(out, open(os.path.join(rdir, "gt.json"), "w"), indent=1)
    return out
