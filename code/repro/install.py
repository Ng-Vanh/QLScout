"""Install the small reproduction package into the work directory, or check a finished run against it.

    python repro/install.py --archive qlscout-repro.tar.gz       # unpack the 5 cases and their CodeQL databases
    python -m qlscout run --cases repro/cases.json --no-llm      # deterministic RGX search, no network, no API key
    python repro/install.py --check                              # compare the outcomes with repro/expected.json

The archive holds, for each case, its inputs (case.json, delta.json, diff.patch, facts/) and its two CodeQL databases,
so no repository is cloned and no database is built. Database paths in prepared.json are stored relative to the work
directory and are made absolute here. The source trees are not included: the LLM agents read them, so the LLM mode
needs `python -m qlscout prepare --cases repro/cases.json` first (it clones the repositories).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from qlscout import config  # noqa: E402


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def install(archive: str, work: str) -> None:
    sums = os.path.join(HERE, "SHA256SUMS")
    if os.path.isfile(sums):
        want = open(sums).read().split()[0]
        got = _sha256(archive)
        if got != want:
            raise SystemExit(f"checksum mismatch for {archive}: {got} != {want} (SHA256SUMS)")
    os.makedirs(work, exist_ok=True)
    root = os.path.realpath(work)
    with tarfile.open(archive) as tar:
        for m in tar.getmembers():
            dest = os.path.realpath(os.path.join(work, m.name))
            if not dest.startswith(root + os.sep) or m.issym() or m.islnk():
                raise SystemExit(f"unsafe path in archive: {m.name}")
        if hasattr(tarfile, "data_filter"):  # Python 3.12+: refuse unsafe members
            tar.extractall(work, filter="data")
        else:
            tar.extractall(work)
    for c in json.load(open(os.path.join(HERE, "cases.json"))):
        p = os.path.join(work, c["cve"], "prepared.json")
        meta = json.load(open(p))
        for side in ("old", "new"):
            meta[f"db_{side}"] = os.path.join(work, meta[f"db_{side}"]) if not os.path.isabs(meta[f"db_{side}"]) else meta[f"db_{side}"]
        json.dump(meta, open(p, "w"), indent=2)
        print(f"{c['cve']}: {c['lang']}, databases in {os.path.dirname(meta['db_old'])}")
    print(f"installed into {work}")


def check(work: str, run: str) -> int:
    expected = json.load(open(os.path.join(HERE, "expected.json")))
    bad = 0
    for cve, exp in expected.items():
        d = os.path.join(work, cve, "runs", run) if run else os.path.join(work, cve)
        p = os.path.join(d, "result.json")
        if not os.path.isfile(p):
            print(f"{cve}: no result.json in {d}")
            bad += 1
            continue
        got = json.load(open(p)).get("status")
        q = os.path.join(d, "query", "Query.ql")
        qh = hashlib.sha256(open(q, "rb").read()).hexdigest()[:16] if os.path.isfile(q) else ""
        same_q = "same query" if qh == exp["query_sha256_16"] else "different query text"
        ok = got == exp["status"]
        bad += not ok
        print(f"{cve}: {got} (expected {exp['status']}){'' if ok else '  <-- differs'}; {same_q}")
    print("all outcomes as expected" if not bad else f"{bad} case(s) differ")
    return 1 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", help="qlscout-repro.tar.gz (from the release or the Zenodo record)")
    ap.add_argument("--work", default=config.WORK, help="work directory (default: QLSCOUT_WORK or work/qlscout)")
    ap.add_argument("--check", action="store_true", help="compare finished runs with repro/expected.json")
    ap.add_argument("--run", default=os.environ.get("QLSCOUT_RUN", ""), help="run name, if the runs used QLSCOUT_RUN")
    args = ap.parse_args(argv)
    if args.check:
        return check(args.work, args.run)
    if not args.archive:
        ap.error("--archive is required unless --check is given")
    install(args.archive, args.work)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
