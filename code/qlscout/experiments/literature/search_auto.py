"""Automatic part of the literature search: OpenAlex and arXiv.

Runs every keyword group of queries.json on both sources and stores the raw
records, so the search can be re-run and checked. The manual part (ACM DL,
IEEE Xplore) is described in README.md.

    python -m qlscout.experiments.literature.search_auto [--out DIR]

Output (DIR defaults to data/auto; the search of the essay ran 2026-12-01 to 2026-12-13):
    openalex_<group>.jsonl, arxiv_<group>.jsonl   one record per line
    counts.json                                   date, query and count per source and group
"""
from __future__ import annotations

import argparse
import os
import datetime as dt
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
UA = "qlscout-literature-search/1.0"
ARXIV_CATS = "(cat:cs.CR OR cat:cs.SE OR cat:cs.PL)"
ATOM = "{http://www.w3.org/2005/Atom}"


def _get(url: str, tries: int = 5) -> bytes:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception:  # network hiccup or rate limit: back off and retry
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))
    raise RuntimeError("unreachable")


def _abstract(inv: dict | None) -> str:
    if not inv:
        return ""
    pos = {p: w for w, ps in inv.items() for p in ps}
    return " ".join(pos[i] for i in sorted(pos))


def openalex(query: str, since: str) -> list[dict]:
    flt = f"title_and_abstract.search:{query},from_publication_date:{since}"
    # page= paging (no key needed up to 10,000 results); cursor paging needs an API key
    out, page = [], 1
    while True:
        url = (f"https://api.openalex.org/works?per-page=200&page={page}&sort=publication_date:desc"
               + "&filter=" + urllib.parse.quote(flt))
        if os.environ.get("OPENALEX_API_KEY"):  # without a key OpenAlex allows $0.10 a day per IP
            url += "&api_key=" + os.environ["OPENALEX_API_KEY"]
        d = json.loads(_get(url))
        for w in d["results"]:
            loc = (w.get("primary_location") or {}).get("source") or {}
            topic = w.get("primary_topic") or {}
            out.append({
                "source": "openalex",
                "id": w["id"],
                "doi": (w.get("doi") or "").replace("https://doi.org/", "").lower() or None,
                "title": w.get("display_name") or "",
                "year": w.get("publication_year"),
                "venue": loc.get("display_name"),
                "type": w.get("type"),
                "field": (topic.get("field") or {}).get("display_name"),
                "abstract": _abstract(w.get("abstract_inverted_index")),
            })
        if not d["results"] or len(out) >= d["meta"]["count"]:
            break
        page += 1
        time.sleep(0.2)
    return out


def arxiv(query: str, since: str, until: str) -> list[dict]:
    q = (f"({query}) AND {ARXIV_CATS} AND submittedDate:[{since.replace('-', '')}0000 TO "
         f"{until.replace('-', '')}2359]")
    out, start, total = [], 0, None
    while total is None or start < total:
        url = ("https://export.arxiv.org/api/query?max_results=200&start=" + str(start)
               + "&search_query=" + urllib.parse.quote(q))
        root = ET.fromstring(_get(url))
        total = int(root.find("{http://a9.com/-/spec/opensearch/1.1/}totalResults").text)
        entries = root.findall(ATOM + "entry")
        for e in entries:
            doi = e.find("{http://arxiv.org/schemas/atom}doi")
            out.append({
                "source": "arxiv",
                "id": e.find(ATOM + "id").text.strip(),
                "doi": doi.text.strip().lower() if doi is not None else None,
                "title": " ".join(e.find(ATOM + "title").text.split()),
                "year": int(e.find(ATOM + "published").text[:4]),
                "venue": "arXiv",
                "type": "preprint",
                "field": None,
                "abstract": " ".join(e.find(ATOM + "summary").text.split()),
            })
        if not entries:
            break
        start += len(entries)
        time.sleep(3.5)  # arXiv API terms: at most one request every three seconds
    return out


def main() -> None:
    today = dt.date.today().isoformat()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "data" / "auto")
    a = ap.parse_args()
    q = json.loads((HERE / "queries.json").read_text())
    since = q["period"]["from"]
    a.out.mkdir(parents=True, exist_ok=True)
    counts = {"date": today, "period": [since, today], "arxiv_categories": ARXIV_CATS, "runs": []}
    for gid, g in q["groups"].items():
        for src, fn in (("openalex", lambda s: openalex(s, since)),
                        ("arxiv", lambda s: arxiv(s, since, today))):
            path = a.out / f"{src}_{gid}.jsonl"
            if path.exists():  # resume: a finished (source, group) is not fetched again
                recs = [json.loads(x) for x in path.read_text().splitlines()]
            else:
                recs = fn(g[src])
                tmp = path.with_suffix(".part")
                with open(tmp, "w") as f:
                    for r in recs:
                        r["group"] = gid
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                tmp.rename(path)
            counts["runs"].append({"source": src, "group": gid, "query": g[src], "count": len(recs)})
            print(f"{src:9} {gid:10} {len(recs)}", flush=True)
    (a.out / "counts.json").write_text(json.dumps(counts, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
