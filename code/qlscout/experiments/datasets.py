from __future__ import annotations

import csv
import json
import os
import random
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from .. import config
from ..cases.build import DEV_JAVA, SMOKE_JAVA, norm_cwe
from .published import RESULTS, ABLATION, CROSS_MODEL, cve_list

QLCODER = os.environ.get("QLCODER_DIR", os.path.join(config.ROOT, "work", "baselines", "qlcoder"))
DATA = os.path.join(config.PKG, "experiments", "data")
SEED = 2026
J60 = 60


def _osv(cve: str) -> dict:
    cache = os.path.join(DATA, "osv", f"{cve}.json")
    if os.path.isfile(cache):
        return json.load(open(cache))
    try:
        with urllib.request.urlopen(f"https://api.osv.dev/v1/vulns/{cve}", timeout=30) as r:
            d = json.load(r)
    except Exception:  # noqa: BLE001
        d = {}
    if d:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        json.dump(d, open(cache, "w"))
    return d


def _case(row: dict, split: str, osv: dict) -> dict:
    text = ((osv.get("summary") or "") + "\n" + (osv.get("details") or "")).strip()
    return {"cve": row["cve_id"], "lang": "java", "repo": row["github_url"], "fix_commits": row["fix_commit_ids"].split(";"),
            "buggy_commit": row.get("buggy_commit_id", ""), "cwe": norm_cwe(row["cwe_id"]), "advisory": text, "split": split,
            "published": (osv.get("published") or "")[:10]}


def stratified(cves: list[str], cwe: dict, n: int, seed: int = SEED) -> list[str]:
    """Proportional allocation by CWE (largest remainder), then a seeded sample inside each stratum."""
    groups = defaultdict(list)
    for c in sorted(cves):
        groups[cwe[c]].append(c)
    total = len(cves)
    quota = {g: n * len(v) / total for g, v in groups.items()}
    alloc = {g: int(q) for g, q in quota.items()}
    for g in sorted(groups, key=lambda g: (-(quota[g] - alloc[g]), g))[: n - sum(alloc.values())]:
        alloc[g] += 1
    rng = random.Random(seed)
    out = []
    for g in sorted(groups):
        out += rng.sample(groups[g], alloc[g])
    return sorted(out)


def build(fetch: bool = True) -> dict:
    rows = {r["cve_id"]: r for r in csv.DictReader(open(os.path.join(QLCODER, "data", "project_info.csv")))}
    dev = set(DEV_JAVA)
    smoke = set(SMOKE_JAVA)
    test = [c for c in rows if c not in dev | smoke]
    osv = {}
    if fetch:
        with ThreadPoolExecutor(8) as ex:
            osv = dict(zip(test, ex.map(_osv, test)))
    cases = [_case(rows[c], "test", osv.get(c, {})) for c in test]
    cwe = {c["cve"]: c["cwe"] for c in cases}
    j60 = stratified(test, cwe, J60)

    def write(name: str, items: list) -> None:
        json.dump(items, open(os.path.join(config.CASES, name), "w"), indent=2)

    by = {c["cve"]: c for c in cases}
    write("test_java.json", cases)
    write("test_j60.json", [by[c] for c in j60])
    qlc = sorted(set(cve_list(RESULTS["QLCoder"])) & set(test))
    write("test_qlc.json", [by[c] for c in qlc])
    abl = sorted(cve_list(ABLATION["QLCoder"]))
    xm = sorted(cve_list(CROSS_MODEL["Claude-qlcoder"]))
    dev_cases = {c["cve"]: c for c in json.load(open(os.path.join(config.CASES, "dev_java.json")))}
    write("qlabl20.json", [by.get(c) or dev_cases[c] for c in abl])
    write("qlxm20.json", [by.get(c) or dev_cases[c] for c in xm])

    manifest = {
        "seed": SEED,
        "D-dev-J": {"file": "dev_java.json", "n": len(dev)},
        "D-dev-P": {"file": "dev_python.json", "n": len(json.load(open(os.path.join(config.CASES, "dev_python.json"))))},
        "D-smoke": {"file": "smoke_java.json", "n": len(smoke)},
        "D-test-J": {"file": "test_java.json", "n": len(test)},
        "D-test-J60": {"file": "test_j60.json", "n": len(j60), "strata": _count(cwe[c] for c in j60)},
        "D-QLC": {"file": "test_qlc.json", "n": len(qlc)},
        "D-QLabl20": {"file": "qlabl20.json", "n": len(abl), "in_test": sum(c in by for c in abl), "in_dev": sum(c in dev for c in abl)},
        "D-QLxm20": {"file": "qlxm20.json", "n": len(xm), "in_test": sum(c in by for c in xm), "in_dev": sum(c in dev for c in xm)},
        "D-post": {"rule": "D-test-J with OSV 'published' after the model's training cutoff; see post_cutoff()",
                   "missing_date": sum(not c["published"] for c in cases)},
        "D-test-P": {"status": "to build (T6): OSV/GHSA Python CVEs with fix commit, taint class, manual GT"},
    }
    os.makedirs(DATA, exist_ok=True)
    json.dump(manifest, open(os.path.join(DATA, "datasets.json"), "w"), indent=2)
    return manifest


def post_cutoff(cutoff: str) -> list[str]:
    """D-post: test CVEs published strictly after `cutoff` (YYYY-MM-DD), e.g. the LLM's knowledge cutoff."""
    cases = json.load(open(os.path.join(config.CASES, "test_java.json")))
    return [c["cve"] for c in cases if c.get("published") and c["published"] > cutoff]


def all_cases() -> list[str]:
    """Every case file the experiments touch, in the order their databases should be built."""
    return ["dev_java.json", "dev_python.json", "smoke_java.json", "test_java.json"]


def _count(xs) -> dict:
    out: dict = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return dict(sorted(out.items()))
