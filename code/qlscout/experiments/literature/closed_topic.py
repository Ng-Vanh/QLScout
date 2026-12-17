"""How many records removed by rule A5 (no open-access full text) are on the core topic?

Rule A5 removes records whose full text is not open (essay, Section 2.2). To bound what this
restriction may miss, this script counts the A5 records whose title or abstract contains a core
phrase of the task-specific keyword groups G1-G3 (queries.json). G4 (LLMs and verification) is
left out because its terms are generic. The count is an upper bound on the relevant works lost:
a phrase match is necessary for inclusion, not sufficient.

    python -m qlscout.experiments.literature.closed_topic

Writes data/screening/closed_topic.json.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCREENING = HERE / "data" / "screening"

# Core phrases of G1-G3, as in queries.json, with simple morphological variants.
CORE = {
    "G1_task": r"codeql|static[- ]analysis quer(y|ies)|(checker|quer(y|ies)|rule)s? (synthes|generat|inferen)",
    "G2_taint": r"taint (specification|spec)s?|source[s]?[- /]+sink[s]? (specification|inference|identification)"
                r"|sanitizer[s]? (inference|identification|learning)|(infer|learn)\w* (taint|source|sink|sanitizer)",
    "G3_patch": r"vulnerability signature|variant analysis|recurring vulnerabilit|learning from (fixes|patches)"
                r"|(patch|fix)[- ]based (detect|signature|analysis)|(security|vulnerability) (patch|fix)\w* .{0,40}(detect|signature|rule)",
}
CORE_RE = {g: re.compile(p, re.I) for g, p in CORE.items()}


def main() -> None:
    hits, total = [], 0
    for line in (SCREENING / "records.jsonl").open():
        r = json.loads(line)
        if r.get("automation") != "A5_closed":
            continue
        total += 1
        text = f"{r.get('title', '')} {r.get('abstract') or ''}"
        groups = [g for g, rx in CORE_RE.items() if rx.search(text)]
        if groups:
            hits.append({"key": r.get("key"), "title": r.get("title"), "year": r.get("year"),
                         "venue": r.get("venue"), "groups": groups})
    by_group = Counter(g for h in hits for g in h["groups"])
    out = {"a5_records": total, "core_topic_match": len(hits),
           "by_group": dict(sorted(by_group.items())), "phrases": CORE,
           "note": "upper bound on relevant works removed by A5: a core-phrase match is necessary, not sufficient",
           "records": sorted(hits, key=lambda h: (-(h["year"] or 0), h["title"] or ""))}
    (SCREENING / "closed_topic.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"A5 records: {total}; core-topic match: {len(hits)} {dict(by_group)}")


if __name__ == "__main__":
    main()
