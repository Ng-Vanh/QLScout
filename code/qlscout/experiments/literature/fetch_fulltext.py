"""Downloads open-access full texts of the records that passed (or are pending in) title/abstract screening.

    python -m qlscout.experiments.literature.fetch_fulltext [--all-screened]

Records: the LLM includes and unsures of data/screening/validation.csv (with --all-screened: every record whose
final screening decision is include, i.e. the rows of fulltext.csv). For each record the sources are tried in
order, and the first file that is really a PDF is kept:
    1. arXiv, when the record has an arXiv id;
    2. every location OpenAlex lists for the work (pdf_url, or an arXiv landing page);
    3. arXiv search by exact title;
    4. Semantic Scholar (openAccessPdf, arXiv id).
Text is extracted with PyMuPDF. Re-runnable: records already fetched are skipped.

Output in data/fulltext/:
    pdf/<name>.pdf, txt/<name>.txt
    manifest.csv   key, title, status (ok | not_found), source, pdf_url, pages, chars, landing (DOI or URL)
Records not found are behind a paywall: download them through the library (landing column) into pdf/ under the
name in the manifest, then re-run to extract the text.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCR = HERE / "data" / "screening"
OUT = HERE / "data" / "fulltext"
UA = "Mozilla/5.0 (literature-review fetcher)"
ATOM = "{http://www.w3.org/2005/Atom}"


def _get(url: str, timeout: int = 60, tries: int = 2) -> bytes | None:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and i < tries - 1:
                time.sleep(10)
                continue
            return None
        except Exception:  # noqa: BLE001 - unreachable host, timeout: try the next source
            return None
    return None


def _norm(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def _name(key: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", key)[:120]


def _arxiv_ids(rec: dict) -> list[str]:
    out = []
    for i in rec.get("ids", []) + [rec.get("doi") or ""]:
        m = re.search(r"arxiv\.org/abs/([^v\s]+)|10\.48550/arxiv\.(\S+)", i or "", re.I)
        if m:
            out.append(m.group(1) or m.group(2))
    return list(dict.fromkeys(out))


def openalex_candidates(rec: dict) -> list[tuple[str, str]]:
    oid = next((i for i in rec.get("ids", []) if "openalex.org" in i), None)
    ref = (oid.rsplit("/", 1)[1] if oid else f"doi:{rec['doi']}" if rec.get("doi") else None)
    if not ref:
        return []
    raw = _get(f"https://api.openalex.org/works/{ref}?select=locations,ids")
    if not raw:
        return []
    out = []
    for loc in json.loads(raw).get("locations") or []:
        if loc.get("pdf_url"):
            out.append(("openalex:" + ((loc.get("source") or {}).get("display_name") or "oa"), loc["pdf_url"]))
        m = re.search(r"arxiv\.org/abs/([^v\s?#]+)", loc.get("landing_page_url") or "")
        if m:
            out.append(("arxiv", f"https://arxiv.org/pdf/{m.group(1)}"))
    return out


def arxiv_title(rec: dict) -> list[tuple[str, str]]:
    words = re.sub(r"[^\w\s-]", " ", rec["title"]).split()[:14]
    if not words:
        return []
    q = "ti:\"" + " ".join(words) + "\""
    raw = _get("https://export.arxiv.org/api/query?max_results=5&search_query=" + urllib.parse.quote(q))
    time.sleep(3.1)  # arXiv API terms
    if not raw:
        return []
    want = _norm(rec["title"])
    for e in ET.fromstring(raw).findall(ATOM + "entry"):
        if _norm(e.find(ATOM + "title").text) == want:
            aid = e.find(ATOM + "id").text.rsplit("/abs/", 1)[1]
            return [("arxiv-title", f"https://arxiv.org/pdf/{aid}")]
    return []


def s2(rec: dict) -> list[tuple[str, str]]:
    ref = f"DOI:{rec['doi']}" if rec.get("doi") else None
    if not ref:
        return []
    raw = _get(f"https://api.semanticscholar.org/graph/v1/paper/{urllib.parse.quote(ref)}?fields=openAccessPdf,externalIds")
    time.sleep(1.1)
    if not raw:
        return []
    d = json.loads(raw)
    out = []
    if (d.get("openAccessPdf") or {}).get("url"):
        out.append(("semanticscholar", d["openAccessPdf"]["url"]))
    if (d.get("externalIds") or {}).get("ArXiv"):
        out.append(("arxiv-s2", f"https://arxiv.org/pdf/{d['externalIds']['ArXiv']}"))
    return out


def extract(pdf: Path, txt: Path) -> tuple[int, int]:
    import fitz  # PyMuPDF

    with fitz.open(pdf) as doc:
        text = "\n".join(p.get_text() for p in doc)
        pages = doc.page_count
    txt.write_text(text)
    return pages, len(text)


def fetch(rec: dict, pdf: Path) -> tuple[str, str]:
    tried = set()
    steps = [lambda: [("arxiv", f"https://arxiv.org/pdf/{a}") for a in _arxiv_ids(rec)],
             lambda: openalex_candidates(rec), lambda: arxiv_title(rec), lambda: s2(rec)]
    for step in steps:
        for src, url in step():
            if url in tried:
                continue
            tried.add(url)
            data = _get(url, timeout=90)
            if src.startswith("arxiv"):
                time.sleep(3.1)
            if data and data[:5] == b"%PDF-":
                pdf.write_bytes(data)
                return src, url
    return "", ""


def landing(rec: dict) -> str:
    return "https://doi.org/" + rec["doi"] if rec.get("doi") else rec["ids"][0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all-screened", action="store_true", help="the rows of fulltext.csv instead of LLM include+unsure")
    a = ap.parse_args()
    recs = {json.loads(x)["key"]: json.loads(x) for x in (SCR / "records.jsonl").read_text().splitlines()}
    src_csv = SCR / ("fulltext.csv" if a.all_screened else "validation.csv")
    with open(src_csv, newline="") as f:
        rows = [r for r in csv.DictReader(f) if a.all_screened or r["why_checked"] in ("llm_include", "llm_unsure")]
    (OUT / "pdf").mkdir(parents=True, exist_ok=True)
    (OUT / "txt").mkdir(parents=True, exist_ok=True)
    man_p = OUT / "manifest.csv"
    old = {}
    if man_p.exists():
        with open(man_p, newline="") as f:
            old = {r["key"]: r for r in csv.DictReader(f)}

    man = []
    for n, row in enumerate(rows, 1):
        rec = recs[row["key"]]
        name = _name(rec["key"])
        pdf, txt = OUT / "pdf" / f"{name}.pdf", OUT / "txt" / f"{name}.txt"
        o = old.get(rec["key"], {})
        src, url = o.get("source", ""), o.get("pdf_url", "")
        if not pdf.exists() and o.get("status") != "not_found":
            src, url = fetch(rec, pdf)
        elif pdf.exists() and not src:
            src = "manual"
        m = {"key": rec["key"], "llm_decision": row.get("llm_decision", ""), "title": rec["title"], "name": name,
             "status": "not_found", "source": src, "pdf_url": url, "pages": "", "chars": "", "landing": landing(rec)}
        if pdf.exists():
            try:
                m["pages"], m["chars"] = extract(pdf, txt) if not txt.exists() else (o.get("pages", ""), o.get("chars", ""))
                m["status"] = "ok"
            except Exception as e:  # noqa: BLE001 - broken PDF: keep it listed for a manual download
                m["status"] = f"bad_pdf: {str(e)[:80]}"
        man.append(m)
        print(f"{n:3}/{len(rows)} {m['status']:9} {src or '-':22} {rec['title'][:70]}", flush=True)

    with open(man_p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(man[0]))
        w.writeheader()
        w.writerows(man)
    ok = sum(m["status"] == "ok" for m in man)
    print(f"full text: {ok}/{len(man)} found, {len(man) - ok} to download by hand (see manifest.csv)")


if __name__ == "__main__":
    main()
