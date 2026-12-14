"""Screening of the literature search and the counts of the PRISMA 2020 flow diagram.

    python -m qlscout.experiments.literature.screen [--auto DIR] [--no-llm] [--workers N]

Re-runnable: every step reads what earlier runs and people wrote and only adds what is missing.

1. Identification: reads the OpenAlex and arXiv records of search_auto.py (data/auto/ by default).
2. Duplicates: records are merged when they share a DOI, an arXiv id (arXiv DOI 10.48550/arxiv.<id>) or a
   normalized title (at least 30 characters).
3. Automation tools (PRISMA "records marked as ineligible by automation tools"): the fixed rules in RULES below.
4. Title/abstract screening by an LLM against the inclusion criteria of the essay (Section 2.2), one call per
   record, cached in llm_screening.jsonl. Endpoint and model: LLM_BASE_URL, LLM_MODEL, DEEPSEEK_API_KEY (.env).
5. Human check (validation.csv, filled by a person): every record the LLM included or was unsure about, and a
   random sample of the records it excluded. The human decision overrides the LLM; the sample of exclusions
   estimates how many relevant works the LLM missed.
6. Full text (fulltext.csv, filled by a person) and citation searching (snowball.csv, filled by a person).
7. prisma.json, prisma.md and prisma_flow.tex (TikZ figure) from whatever has been filled so far.

Files in data/screening/ (columns marked * are filled by people; the script never overwrites them):
    records.jsonl          deduplicated records with their automation status
    llm_screening.jsonl    LLM decisions (cache)
    validation.csv         *human_decision (include|exclude), *human_note
    fulltext.csv           *retrieved (yes|no), *decision (include|exclude), *reason
    snowball.csv           *title, *doi, *found_via, *retrieved, *decision, *reason
    prisma.json / prisma.md / prisma_flow.tex
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import random
import re
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "screening"
SEED = 20261211
EXCLUDE_SAMPLE = 0.10  # share of LLM exclusions checked by a person
EXCLUDE_SAMPLE_MIN = 50

# ---------------------------------------------------------------- automation rules (fixed, reported in the essay)
NOT_RESEARCH_TYPES = {"dataset", "software", "other", "paratext", "editorial", "erratum", "letter", "peer-review",
                      "retraction", "libguides", "supplementary-materials", "standard", "grant"}
# OpenAlex primary-topic fields kept; None = no field (all arXiv records, some OpenAlex records)
KEPT_FIELDS = {None, "Computer Science", "Engineering", "Mathematics", "Decision Sciences"}
TOPIC = re.compile(r"vulnerab|exploit|secur|attack|malware|taint|sanitiz|injection|\bcve\b|\bcwe\b|"
                   r"static analy|program analy|code analy|codeql|semgrep|checker|bug|defect|"
                   r"verif|patch", re.I)
RULES = {
    "A1_type": "not a research record (OpenAlex type: dataset, software, editorial, erratum, ...)",
    "A2_field": "OpenAlex field outside computing (not Computer Science, Engineering, Mathematics, Decision Sciences)",
    "A3_year": "published before 2015",
    "A4_topic": "no security or program-analysis term in title and abstract",
    "A5_closed": "no open-access full text (OpenAlex open_access.is_oa is false and the work is not on arXiv)",
}


def automation(r: dict, oa: dict[str, bool] | None = None) -> str | None:
    if r.get("type") in NOT_RESEARCH_TYPES:
        return "A1_type"
    if r.get("field") not in KEPT_FIELDS:
        return "A2_field"
    if (r.get("year") or 0) < 2015:
        return "A3_year"
    if not TOPIC.search(f"{r.get('title', '')} {r.get('abstract', '')}"):
        return "A4_topic"
    if oa is not None and not is_open(r, oa):
        return "A5_closed"
    return None


def _openalex_ids(r: dict) -> list[str]:
    return [i.rsplit("/", 1)[1] for i in r.get("ids", []) if "openalex.org" in i]


def is_open(r: dict, oa: dict[str, bool]) -> bool:
    return "arxiv" in r.get("sources", []) or bool(_arxiv_id(r)) or any(oa.get(w) for w in _openalex_ids(r))


def load_oa(recs: list[dict], cache: Path) -> dict[str, bool]:
    """open_access.is_oa of every OpenAlex work in `recs`, cached in oa_status.json (one lookup per 50 works)."""
    import time
    import urllib.request

    oa = json.loads(cache.read_text()) if cache.exists() else {}
    todo = sorted({w for r in recs for w in _openalex_ids(r)} - set(oa))
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        url = ("https://api.openalex.org/works?per-page=50&select=id,open_access&filter=openalex_id:" + "|".join(chunk))
        for attempt in range(5):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "qlscout-literature-search/1.0"})
                with urllib.request.urlopen(req, timeout=60) as resp:
                    res = json.load(resp)["results"]
                break
            except Exception:  # noqa: BLE001 - rate limit or network: back off
                if attempt == 4:
                    raise
                time.sleep(5 * (attempt + 1))
        for w in chunk:
            oa[w] = False
        for x in res:
            oa[x["id"].rsplit("/", 1)[1]] = bool((x.get("open_access") or {}).get("is_oa"))
        time.sleep(0.2)
    cache.write_text(json.dumps(oa, indent=0, sort_keys=True))
    return oa


# ---------------------------------------------------------------- inclusion criteria (essay, Section 2.2)
CRITERIA = """Inclusion (both must hold):
  I1. The work synthesizes or infers static-analysis queries (e.g. CodeQL, Semgrep, Datalog), checkers or taint
      specifications (sources, sinks, sanitizers), or derives vulnerability detectors from patches (signatures,
      variant analysis, recurring vulnerabilities).
  I2. It is evaluated on real vulnerabilities or real programs.
Exclusion:
  E1. It does not produce an analysis of the kind in I1: e.g. it only classifies code as vulnerable (ML/LLM
      detection, prediction), only repairs code, only runs existing tools, is a survey, or is off topic.
  E2. It has no evaluation on real vulnerabilities or real programs (position paper, idea, toy examples only)."""

SYSTEM = f"""You screen titles and abstracts for a systematic literature review (PRISMA 2020).

{CRITERIA}

Decide from the title and abstract only. Screening must not lose relevant works: answer "unsure" when the abstract
is missing or does not say enough to decide, and "include" when I1 is met and I2 is likely.
Answer with one JSON object and nothing else:
{{"decision": "include" | "exclude" | "unsure", "criterion": "I" | "E1" | "E2" | "?", "reason": "<one sentence>"}}"""


def _norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def _arxiv_id(r: dict) -> str | None:
    if r["source"] == "arxiv":
        m = re.search(r"abs/([^v]+)", r["id"])
        return m.group(1) if m else None
    d = r.get("doi") or ""
    return d.split("arxiv.", 1)[1] if d.startswith("10.48550/arxiv.") else None


def _keys(r: dict) -> list[str]:
    ks = []
    if r.get("doi") and not r["doi"].startswith("10.48550/"):
        ks.append("doi:" + r["doi"])
    if (a := _arxiv_id(r)):
        ks.append("arxiv:" + a)
    if len(t := _norm_title(r.get("title", ""))) >= 30:
        ks.append("title:" + t)
    return ks or ["id:" + r["id"]]


def _merge_near_titles(clusters: list[list[dict]]) -> list[list[dict]]:
    """Second pass: clusters whose titles are near-identical (same first 15 normalized characters, and one title a
    prefix of the other with at least 40 characters, or a difflib ratio of at least 0.93, and the same numbers) are one
    work, e.g. a
    preprint with a typo in its title or an arXiv version with a suffix such as '-- Extended Report'."""
    from difflib import SequenceMatcher

    titles = [_norm_title(max(c, key=lambda r: len(r.get("title") or ""))["title"]) for c in clusters]
    parent = list(range(len(clusters)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    blocks: dict[str, list[int]] = {}
    for i, t in enumerate(titles):
        if len(t) >= 30:
            blocks.setdefault(t[:15], []).append(i)
    for idx in blocks.values():
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                a, b = titles[idx[x]], titles[idx[y]]
                short, long_ = sorted((a, b), key=len)
                if re.findall(r"\d+", a) != re.findall(r"\d+", b):  # series records differ only in numbers
                    continue
                if (len(short) >= 40 and long_.startswith(short)) or SequenceMatcher(None, a, b).ratio() >= 0.93:
                    parent[find(idx[x])] = find(idx[y])
    groups: dict[int, list[dict]] = {}
    for i, c in enumerate(clusters):
        groups.setdefault(find(i), []).extend(c)
    return list(groups.values())


def dedup(recs: list[dict]) -> list[dict]:
    """Merges records sharing any key. The kept record is the one with an abstract, OpenAlex before arXiv (venue,
    type and field come from OpenAlex); sources, groups and ids of all copies are kept."""
    clusters: list[list[dict]] = []
    owner: dict[str, int] = {}
    for r in recs:
        hit = {owner[k] for k in _keys(r) if k in owner}
        if hit:
            i = min(hit)
            for j in sorted(hit - {i}, reverse=True):  # r links two clusters: merge them
                clusters[i].extend(clusters[j])
                for x in clusters[j]:
                    for k in _keys(x):
                        owner[k] = i
                clusters[j] = []
        else:
            i = len(clusters)
            clusters.append([])
        clusters[i].append(r)
        for k in _keys(r):
            owner[k] = i
    clusters = _merge_near_titles([c for c in clusters if c])
    out = []
    for c in clusters:
        best = max(c, key=lambda r: (bool(r.get("abstract")), r["source"] == "openalex", len(r.get("abstract") or "")))
        m = dict(best)
        m["key"] = _keys(best)[0]
        m["sources"] = sorted({r["source"] for r in c})
        m["groups"] = sorted({r["group"] for r in c})
        m["ids"] = sorted({r["id"] for r in c})
        m["doi"] = next((r["doi"] for r in c if r.get("doi") and not r["doi"].startswith("10.48550/")), m.get("doi"))
        if not m.get("field"):
            m["field"] = next((r["field"] for r in c if r.get("field")), None)
        out.append(m)
    return out


# ---------------------------------------------------------------- LLM screening
def _load_dotenv() -> None:
    try:
        from qlscout import config
        config.load_dotenv(str(HERE / ".env"))  # literature/.env first: it wins over the repo .env (setdefault)
        config.load_dotenv()
    except Exception:  # noqa: BLE001 - .env is optional
        pass


def llm_screen(recs: list[dict], cache: Path, workers: int) -> dict[str, dict]:
    done = {}
    if cache.exists():
        for line in cache.read_text().splitlines():
            d = json.loads(line)
            done[d["key"]] = d
    todo = [r for r in recs if r["key"] not in done]
    if not todo:
        return done
    _load_dotenv()
    from qlscout.agents.llm import LLMConfig, _post, extract_json

    cfg = LLMConfig.from_env()
    if not cfg.api_key:
        print(f"LLM: no API key, {len(todo)} records left unscreened (set DEEPSEEK_API_KEY or LLM_API_KEY)")
        return done
    lock, stop = threading.Lock(), threading.Event()
    failed: list[str] = []

    def one(r: dict) -> dict | None:
        if stop.is_set():
            return None
        user = (f"Title: {r['title']}\nYear: {r.get('year')}\nVenue: {r.get('venue') or '-'}\nType: {r.get('type')}\n"
                f"Abstract: {r.get('abstract') or '(no abstract available)'}")
        payload = {"model": cfg.model, "temperature": 0.0, "max_tokens": cfg.max_tokens,
                   "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}
        if cfg.extra_body:
            payload.update(cfg.extra_body)
        err = None
        for _ in range(3):
            try:
                ans = extract_json(_post(cfg, payload)["choices"][0]["message"].get("content") or "")
                if ans.get("decision") in ("include", "exclude", "unsure"):
                    return {"key": r["key"], "model": cfg.model, "decision": ans["decision"],
                            "criterion": str(ans.get("criterion", "")), "reason": str(ans.get("reason", ""))}
                err = f"bad decision {ans.get('decision')!r}"
            except RuntimeError as e:  # request rejected (4xx: key, balance) or failed after backoff: stop the run
                err = str(e)[:300]
                stop.set()
                break
            except Exception as e:  # noqa: BLE001 - unparsable answer: ask again
                err = str(e)[:300]
        with lock:
            failed.append(err)
        return None  # not cached: retried on the next run

    print(f"LLM screening: {len(todo)} records with {cfg.model} ({workers} workers)", flush=True)
    with open(cache, "a") as f, ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(one, r) for r in todo]
        for n, fu in enumerate(as_completed(futs), 1):
            d = fu.result()
            if d is None:
                continue
            with lock:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
                f.flush()
                done[d["key"]] = d
            if n % 100 == 0:
                print(f"  {n}/{len(todo)}", flush=True)
    if failed:
        print(f"LLM: {len(failed)} records not screened (re-run to retry); last error: {failed[-1]}")
    return done


# ---------------------------------------------------------------- human files
def _read_csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def _write_csv(p: Path, cols: list[str], rows: list[dict]) -> None:
    tmp = p.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(p)


def _url(r: dict) -> str:
    if r.get("doi"):
        return "https://doi.org/" + r["doi"]
    a = next((i for i in r["ids"] if "arxiv.org" in i), None)
    return a or r["ids"][0]


def write_validation(screened: list[dict], llm: dict[str, dict], p: Path) -> list[dict]:
    """All LLM includes/unsures and a fixed random sample of LLM excludes. Human columns are kept across runs;
    a record once sampled stays in the file."""
    old = {row["key"]: row for row in _read_csv(p)}
    excl = sorted(r["key"] for r in screened if r["key"] in llm and llm[r["key"]]["decision"] == "exclude")
    k = min(len(excl), max(EXCLUDE_SAMPLE_MIN, round(EXCLUDE_SAMPLE * len(excl))))
    sample = set(random.Random(SEED).sample(excl, k))
    rows = []
    for r in screened:
        d = llm.get(r["key"])
        if not d:
            continue
        why = "llm_" + d["decision"] if d["decision"] != "exclude" else "random_exclude_sample"
        if d["decision"] == "exclude" and r["key"] not in sample and r["key"] not in old:
            continue
        o = old.get(r["key"], {})
        rows.append({"key": r["key"], "why_checked": why, "title": r["title"], "year": r.get("year"),
                     "venue": r.get("venue") or "", "url": _url(r), "llm_decision": d["decision"],
                     "llm_criterion": d["criterion"], "llm_reason": d["reason"],
                     "human_decision": o.get("human_decision", ""), "human_note": o.get("human_note", ""),
                     "abstract": r.get("abstract") or ""})
    rows.sort(key=lambda x: (x["why_checked"] != "llm_include", x["why_checked"] != "llm_unsure", x["title"].lower()))
    _write_csv(p, ["key", "why_checked", "title", "year", "venue", "url", "llm_decision", "llm_criterion",
                   "llm_reason", "human_decision", "human_note", "abstract"], rows)
    return rows


UNSURE_EXCLUDED = True  # protocol decision (2026-12-14): records the LLM cannot decide from title and abstract are excluded


def final_screening(screened: list[dict], llm: dict[str, dict], val: list[dict]) -> dict[str, str]:
    """Decision per screened record: the human one when given, otherwise the LLM one. 'unsure' is excluded
    (UNSURE_EXCLUDED) or stays pending."""
    human = {v["key"]: v["human_decision"].strip().lower() for v in val
             if v["human_decision"].strip().lower() in ("include", "exclude")}
    out = {}
    for r in screened:
        k = r["key"]
        out[k] = human.get(k) or (llm[k]["decision"] if k in llm else "pending")
        if out[k] == "unsure":
            out[k] = "exclude" if UNSURE_EXCLUDED else "pending"
    return out


FT_COLS = ["key", "title", "year", "url", "retrieved", "decision", "reason", "by"]


def _review_decisions() -> dict[str, dict]:
    """Full-text decisions: author overrides (fulltext_overrides.csv) over the LLM full-text review
    (data/review/reviews.jsonl, review_fulltext.py); the reason is the violated criterion."""
    out = {}
    rp = HERE / "data" / "review" / "reviews.jsonl"
    if rp.exists():
        for line in rp.read_text().splitlines():
            d = json.loads(line)
            v = d["review"]
            crit = str(v.get("criteria", ""))
            reason = "" if v.get("eligible") else ("E2 no evaluation on real programs" if "E2" in crit and "E1" not in crit
                                                   else "E1 does not synthesize or infer an analysis")
            out[d["key"]] = {"decision": "include" if v.get("eligible") else "exclude", "reason": reason,
                             "by": "llm-fulltext-review"}
    for o in _read_csv(OUT / "fulltext_overrides.csv"):
        out[o["key"]] = {"decision": o["decision"], "reason": o["reason"], "by": "author"}
    return out


def write_fulltext(recs: dict[str, dict], included: list[str], p: Path) -> list[dict]:
    """retrieved: from data/fulltext/manifest.csv (fetch_fulltext.py, or a PDF saved by hand); decision and reason:
    kept when filled by hand, otherwise from _review_decisions()."""
    old = {row["key"]: row for row in _read_csv(p)}
    man = {m["key"]: m for m in _read_csv(HERE / "data" / "fulltext" / "manifest.csv")}
    rev = _review_decisions()
    rows = []
    for k in included:
        r, o, d = recs[k], old.get(k, {}), rev.get(k, {})
        got = "yes" if man.get(k, {}).get("status") == "ok" else o.get("retrieved", "")
        manual = o.get("decision") and o.get("by", "") in ("", "human")
        rows.append({"key": k, "title": r["title"], "year": r.get("year"), "url": _url(r), "retrieved": got,
                     "decision": o["decision"] if manual else (d.get("decision", "") if got == "yes" else ""),
                     "reason": o.get("reason", "") if manual else (d.get("reason", "") if got == "yes" else ""),
                     "by": (o.get("by") or "human") if manual else (d.get("by", "") if got == "yes" else "")})
    rows.sort(key=lambda x: x["title"].lower())
    _write_csv(p, FT_COLS, rows)
    return rows


SNOW_COLS = ["title", "doi", "found_via", "retrieved", "decision", "reason"]


def read_snowball(p: Path, recs: list[dict]) -> tuple[list[dict], int]:
    """Citation-searching records not already found by the database search (those are counted once, there)."""
    if not p.exists():
        _write_csv(p, SNOW_COLS, [])
        return [], 0
    known = {k for r in recs for k in _keys(r)}
    rows, dup = [], 0
    for s in _read_csv(p):
        if not s.get("title", "").strip():
            continue
        r = {"source": "snowball", "id": s.get("doi") or s["title"], "doi": (s.get("doi") or "").strip().lower() or None,
             "title": s["title"]}
        if any(k in known for k in _keys(r)):
            dup += 1
            continue
        rows.append(s)
    return rows, dup


# ---------------------------------------------------------------- counts and outputs
def _yes(v: str) -> bool:
    return (v or "").strip().lower() in ("yes", "y", "1", "true")


def kappa(a: list[str], b: list[str]) -> float | None:
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


def reports(rows: list[dict]) -> dict:
    sought = len(rows)
    not_ret = sum(1 for r in rows if (r.get("retrieved") or "").strip().lower() in ("no", "n", "0", "false"))
    assessed = [r for r in rows if _yes(r.get("retrieved", ""))]
    dec = [r for r in assessed if (r.get("decision") or "").strip().lower() in ("include", "exclude")]
    excl = Counter((r.get("reason") or "unspecified").strip() for r in dec if r["decision"].strip().lower() == "exclude")
    return {"sought": sought, "not_retrieved": not_ret, "assessed": len(assessed),
            "pending": sought - not_ret - len(dec), "excluded": sum(excl.values()), "excluded_by_reason": dict(excl),
            "included": sum(1 for r in dec if r["decision"].strip().lower() == "include")}


RULE_LABEL = {"A1_type": "not a research work", "A2_field": "outside computing", "A3_year": "before 2015",
              "A4_topic": "no security or analysis term", "A5_closed": "no open-access full text"}


def _reason_groups(d: dict) -> dict:
    """Full-text exclusion reasons grouped by criterion (E1, E2) for the figure."""
    out: dict[str, int] = {}
    for k, v in d.items():
        lab = ("E1: no analysis of the required kind" if k.startswith("E1") else
               "E2: no evaluation on real programs" if k.startswith("E2") else
               "another report of an included study" if "another report" in k else k)
        out[lab] = out.get(lab, 0) + v
    return out


def tikz(c: dict) -> str:
    """PRISMA 2020 flow diagram (databases and citation searching), TikZ; uses only the positioning and
    arrows.meta libraries."""
    idf, scr, ft, sb = c["identification"], c["screening"], c["fulltext"], c["other_methods"]
    db = r"\\ ".join(f"{k} (n = {v:,})" for k, v in idf["by_source"].items())
    auto = r"\\ ".join(rf"\quad {RULE_LABEL.get(k, k)} (n = {v:,})" for k, v in idf["automation"]["by_rule"].items())
    rex = r"\\ ".join(rf"\quad {k} (n = {v})" for k, v in _reason_groups(ft["excluded_by_reason"]).items()) or "--"
    n_db = ft["included"]
    return rf"""% PRISMA 2020 flow diagram, generated by qlscout/experiments/literature/screen.py on {c['date']}
\begin{{tikzpicture}}[font=\scriptsize,
  pbox/.style={{draw, rounded corners=2pt, align=left, text width=6.2cm, inner sep=3pt}},
  pstage/.style={{draw, fill=gray!15, rotate=90, minimum width=#1, text width=#1, align=center, inner sep=2pt, font=\scriptsize\bfseries}},
  parr/.style={{-{{Stealth[length=1.8mm]}}}}]
\def\xr{{7.0}}
\node[pbox] (id) at (0,0) {{Records identified from databases\\ (n = {idf['records']:,}):\\ {db}}};
\node[pbox] (rm) at (\xr,0) {{Records removed before screening:\\ duplicate records (n = {idf['duplicates']:,})\\
  marked ineligible by automation tools\\ (n = {idf['automation']['total']:,}):\\ {auto}}};
\node[pbox] (sc) at (0,-2.4) {{Records screened (title and abstract)\\ (n = {scr['screened']:,})}};
\node[pbox] (ex) at (\xr,-2.4) {{Records excluded (n = {scr['excluded']:,})}};
\node[pbox] (so) at (0,-3.5) {{Reports sought for retrieval\\ (n = {ft['sought']})}};
\node[pbox] (nr) at (\xr,-3.5) {{Reports not retrieved (n = {ft['not_retrieved']})}};
\node[pbox] (el) at (0,-5.4) {{Reports assessed for eligibility\\ (n = {ft['assessed']})}};
\node[pbox] (er) at (\xr,-5.4) {{Reports excluded (n = {ft['excluded']}):\\ {rex}}};
\node[pbox] (in) at (0,-7.9) {{Studies included in the review\\ (n = {c['included']['studies']}): database search {n_db},\\ citation searching {sb['included']}}};
\node[pbox] (sbx) at (\xr,-7.9) {{Citation searching (QLCoder, IRIS, VulFix2Rule)\\ and other sources: records (n = {sb['records']}),\\ reports assessed (n = {sb['assessed']}), included (n = {sb['included']})}};
\foreach \a/\b in {{id/sc, sc/so, so/el, el/in}} \draw[parr] (\a) -- (\b);
\foreach \a/\b in {{id/rm, sc/ex, so/nr, el/er}} \draw[parr] (\a) -- (\b);
\draw[parr] (sbx) -- (in);
\node[pstage=1.8cm] at (-3.55,0) {{Identification}};
\node[pstage=3.8cm] at (-3.55,-3.9) {{Screening}};
\node[pstage=1.2cm] at (-3.55,-7.9) {{Included}};
\end{{tikzpicture}}
"""


def markdown(c: dict) -> str:
    idf, scr, ft, sb = c["identification"], c["screening"], c["fulltext"], c["other_methods"]
    L = [f"# PRISMA 2020 flow counts ({c['date']})", "", f"Search run: {idf['search_date']}, period {idf['period'][0]} to "
         f"{idf['period'][1]}. Screening model: {scr['llm_model']}.", "", "## Identification", "",
         f"- Records identified from databases: **{idf['records']}**"]
    L += [f"  - {k}: {v}" for k, v in idf["by_source"].items()]
    L += [f"- Duplicate records removed: **{idf['duplicates']}**",
          f"- Records marked ineligible by automation tools: **{idf['automation']['total']}**"]
    L += [f"  - {RULES[k]}: {v}" for k, v in idf["automation"]["by_rule"].items()]
    L += ["", "## Screening (title and abstract)", "",
          f"- Records screened: **{scr['screened']}** (LLM decisions: {scr['llm']})",
          f"- Records excluded: **{scr['excluded']}**; passed to full text: **{scr['included']}**; pending: {scr['pending']}",
          f"- Human check: {scr['human']['checked']} records checked, {scr['human']['overrides']} LLM decisions overridden",
          f"- Agreement LLM vs human (include/exclude, Cohen's kappa): {scr['human']['kappa']} on {scr['human']['checked']} records",
          f"- Random sample of LLM exclusions: {scr['human']['exclude_sample_checked']} checked, "
          f"{scr['human']['exclude_sample_wrong']} relevant (estimated missed works: {scr['human']['estimated_missed']})",
          "", "## Full text", "",
          f"- Reports sought: **{ft['sought']}**; not retrieved: **{ft['not_retrieved']}**; assessed: **{ft['assessed']}**; pending: {ft['pending']}",
          f"- Reports excluded: **{ft['excluded']}**"]
    L += [f"  - {k}: {v}" for k, v in ft["excluded_by_reason"].items()]
    L += ["", "## Other methods (citation searching)", "",
          f"- Records: **{sb['records']}** (plus {sb['already_found']} already found by the database search)",
          f"- Reports sought {sb['sought']}, not retrieved {sb['not_retrieved']}, assessed {sb['assessed']}, "
          f"excluded {sb['excluded']}, included {sb['included']}",
          "", "## Included", "", f"- Studies included in review: **{c['included']['studies']}**",
          "", "## Automation rules", ""]
    L += [f"- {k}: {v}" for k, v in RULES.items()]
    L += ["", "## Screening criteria given to the LLM", "", "```", CRITERIA, "```", ""]
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--auto", type=Path, help="search_auto output (default: data/auto)")
    ap.add_argument("--no-llm", action="store_true", help="only use LLM decisions already cached")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    auto = a.auto or HERE / "data" / "auto"
    OUT.mkdir(parents=True, exist_ok=True)
    counts_in = json.loads((auto / "counts.json").read_text())

    raw = [json.loads(x) for f in sorted(auto.glob("*.jsonl")) for x in f.read_text().splitlines()]
    by_source = Counter(r["source"] for r in raw)
    recs = dedup(raw)
    oa = load_oa([r for r in recs if not automation(r)], OUT / "oa_status.json")
    for r in recs:
        r["automation"] = automation(r, oa)
    with open(OUT / "records.jsonl", "w") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    screened = [r for r in recs if not r["automation"]]
    auto_rule = Counter(r["automation"] for r in recs if r["automation"])

    llm = (llm_screen(screened, OUT / "llm_screening.jsonl", a.workers) if not a.no_llm else
           {d["key"]: d for d in map(json.loads, (OUT / "llm_screening.jsonl").read_text().splitlines())}
           if (OUT / "llm_screening.jsonl").exists() else {})
    llm = {k: v for k, v in llm.items() if k in {r["key"] for r in screened}}
    val = write_validation(screened, llm, OUT / "validation.csv")
    final = final_screening(screened, llm, val)

    checked = [v for v in val if v["human_decision"].strip().lower() in ("include", "exclude")]
    smp = [v for v in checked if v["why_checked"] == "random_exclude_sample"]
    wrong = sum(v["human_decision"].strip().lower() == "include" for v in smp)
    n_llm_excl = sum(d["decision"] == "exclude" for d in llm.values())
    byk = {r["key"]: r for r in recs}
    included = sorted(k for k, d in final.items() if d == "include")
    ft = reports(write_fulltext(byk, included, OUT / "fulltext.csv"))
    sb_rows, sb_dup = read_snowball(OUT / "snowball.csv", recs)
    sb = reports(sb_rows)

    c = {
        "date": dt.date.today().isoformat(),
        "identification": {"search_date": counts_in["date"], "period": counts_in["period"], "records": len(raw),
                           "by_source": {"OpenAlex": by_source["openalex"], "arXiv": by_source["arxiv"]},
                           "duplicates": len(raw) - len(recs),
                           "automation": {"total": sum(auto_rule.values()), "by_rule": dict(sorted(auto_rule.items()))}},
        "screening": {
            "screened": len(screened), "llm_model": next((d["model"] for d in llm.values()), None),
            "llm": dict(Counter(d["decision"] for d in llm.values())),
            "excluded": sum(d == "exclude" for d in final.values()), "included": len(included),
            "pending": sum(d == "pending" for d in final.values()),
            "human": {"checked": len(checked),
                      "overrides": sum(v["human_decision"].strip().lower() != v["llm_decision"] for v in checked),
                      "kappa": kappa([v["human_decision"].strip().lower() for v in checked],
                                     ["exclude" if v["llm_decision"] == "exclude" else "include" for v in checked]),
                      "exclude_sample_checked": len(smp), "exclude_sample_wrong": wrong,
                      "estimated_missed": round(wrong / len(smp) * n_llm_excl, 1) if smp else None}},
        "fulltext": ft,
        "other_methods": {"records": len(sb_rows), "already_found": sb_dup, **sb},
        "included": {"studies": ft["included"] + sb["included"]},
        "rules": RULES,
    }
    (OUT / "prisma.json").write_text(json.dumps(c, indent=2, ensure_ascii=False) + "\n")
    (OUT / "prisma.md").write_text(markdown(c))
    (OUT / "prisma_flow.tex").write_text(tikz(c))
    s = c["screening"]
    print(f"identified {len(raw)}  duplicates {c['identification']['duplicates']}  automation "
          f"{c['identification']['automation']['total']}  screened {s['screened']}  excluded {s['excluded']}  "
          f"to full text {s['included']}  pending {s['pending']}  included {c['included']['studies']}")
    print(f"outputs in {OUT}")


if __name__ == "__main__":
    main()
