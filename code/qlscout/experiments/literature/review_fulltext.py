"""Full-text review of the included works against the essay (eligibility, coverage of the related work, comparison
with QLScout, suggestions for the method and the experiments). Raw notes: nothing is written into the essay.

    python -m qlscout.experiments.literature.review_fulltext [--model deepseek-v4-pro] [--workers 4] [--all]

Inputs:
    data/fulltext/manifest.csv + txt/   full texts (fetch_fulltext.py); by default only LLM "include" records
    the essay: abstract, Section 2.2-2.4 (related work, comparison, gap, requirements), Chapter 3 (method),
               Chapter 4 setup and threats, and the titles of reference.bib
Per work, the model (LLM_BASE_URL, key DEEPSEEK_API_KEY in literature/.env) answers one JSON object (SCHEMA).
Then one synthesis call merges all reviews.

Output in data/review/:
    reviews.jsonl   one review per work (cache: re-runs only review what is missing)
    review.md       per-work notes grouped by decision, then the synthesis
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
FT = HERE / "data" / "fulltext"
OUT = HERE / "data" / "review"
ESSAY = HERE.parents[3] / "paper" / "essay"
PAPER_CHARS = 90_000  # body of a paper sent to the model (references cut first)


def _tex(path: Path, a: int | None = None, b: int | None = None) -> str:
    lines = path.read_text().splitlines()[(a - 1 if a else 0):b]
    return "\n".join(l for l in lines if not l.lstrip().startswith("%"))


def _section(path: Path, start: str, end: str | None) -> str:
    t = path.read_text()
    i = t.find(start)
    j = t.find(end, i + 1) if end else -1
    return t[i:j if j > 0 else None]


def bib_titles() -> list[tuple[str, str]]:
    out = []
    for key, body in re.findall(r"@\w+\{([^,]+),(.*?)\n\}", (ESSAY / "reference.bib").read_text(), re.S):
        m = re.search(r"^\s*title\s*=\s*(.+?),?\s*$", body, re.M)
        if m:
            out.append((key.strip(), re.sub(r"[{}\"]", "", m.group(1)).strip()))
    return out


def essay_context() -> str:
    ch = ESSAY / "Chapter"
    parts = [
        ("ABSTRACT", _section(ch / "0_3_abstract.tex", "Software vulnerabilities", r"\vspace")),
        ("CHAPTER 2.2-2.4: RELATED WORK, COMPARISON, RESEARCH GAP, REQUIREMENTS",
         _section(ch / "2_Survey.tex", r"\section{Related work}", r"\section*{Chapter summary}")),
        ("CHAPTER 3: METHOD (QLScout)", _section(ch / "3_Methodology.tex", r"\section{Problem formulation}", None)),
        ("CHAPTER 4: EXPERIMENTAL SETUP", _section(ch / "4_Experiment_evaluation.tex", r"\section{Experimental setup}",
                                                   r"\section{RQ1")),
        ("CHAPTER 4: THREATS TO VALIDITY", _section(ch / "4_Experiment_evaluation.tex", r"\section{Threats to validity",
                                                    None)),
        ("WORKS ALREADY CITED IN THE ESSAY (bib key: title)", "\n".join(f"{k}: {t}" for k, t in bib_titles())),
    ]
    return "\n\n".join(f"===== {h} =====\n{re.sub(r'(?m)^%.*$', '', t)}" for h, t in parts)


SCHEMA = """{
  "cited_key": "<bib key if the essay already cites this work, else null>",
  "eligible": true | false,              // inclusion criteria I1 and I2 of Section 2.2, judged on the full text
  "criteria": "<I1 met? I2 met? which exclusion (E1/E2) if not, with evidence from the paper>",
  "relevance": 0 | 1 | 2 | 3,            // to QLScout: 0 none, 1 background, 2 related, 3 direct competitor or must-cite
  "decision": "add" | "already_cited" | "optional" | "exclude",
  "subsection": "<where it belongs: 2.2.1 LLM synthesis of queries/checkers | 2.2.2 taint specification inference | 2.2.3 patch signatures | 2.2.4 synthesis from examples | 2.2.5 search techniques | comparison table | none>",
  "summary": "<2-3 sentences: problem, method, evaluation (datasets, numbers)>",
  "difference": "<how QLScout differs: what it does that this work does not, and the reverse>",
  "threat_to_claims": "<does this work weaken a claim of the essay (novelty, 'first', research gap, comparison table)? which, and how to answer; or 'none'>",
  "method_suggestions": ["<concrete idea from this work that could improve QLScout, with where it would plug in>"],
  "experiment_suggestions": ["<baseline, dataset, metric or analysis to add, and why>"],
  "sentence_for_essay": "<one English sentence that could go into Section 2.2, or empty>"
}"""

SYSTEM_TMPL = """You are a reviewer checking the literature review of a master-level essay against a work found by a
PRISMA 2020 systematic search. You get the essay (below) and the full text of one work.

Tasks:
1. Full-text eligibility against the inclusion criteria of Section 2.2: (I1) synthesizes or infers static-analysis
   queries, checkers or taint specifications, or derives detectors from patches; (I2) evaluated on real
   vulnerabilities or real programs. Exclusions: E1 only classifies code / no analysis produced, E2 no evaluation.
2. Coverage: is the work already cited (see the bib list; match by title, also preprint vs. published version)?
   If not, should the essay cite it, and where?
3. Compare it with QLScout precisely (problem, hypothesis space, role of the LLM, acceptance/validation, guarantees,
   datasets, metrics). Be specific; do not praise.
4. Suggestions for QLScout's method and experiments, only if they are concrete and supported by the work.

Write the free-text fields in Vietnamese (keep technical terms and names in English), except "sentence_for_essay"
(English). Answer with ONE JSON object and nothing else, of this form:
{schema}

=================== THE ESSAY ===================
{essay}"""

SYNTH = """Below are full-text reviews (JSON, one per work) of the works included by a PRISMA search, made against
the essay on QLScout. Merge them into a raw report in Vietnamese (Markdown, technical terms in English):
1. "Lit còn thiếu": works to add, ordered by relevance, each with where it goes and the one-sentence reason.
2. "Rủi ro cho các khẳng định của tiểu luận": claims (novelty, research gap, comparison table) weakened by
   some work, and how to answer.
3. "Đề xuất cho phương pháp": merged, deduplicated, ordered by expected value; name the works behind each.
4. "Đề xuất cho thực nghiệm": baselines, datasets, metrics, analyses; same rules.
5. "Bảng so sánh": works that should enter the comparison table, with their values on its dimensions.
Be concrete and short; do not repeat the per-work notes."""


def body(text: str) -> str:
    cut = max(text.rfind("\nReferences"), text.rfind("\nREFERENCES"), text.rfind("\nBibliography"))
    if cut > len(text) * 0.5:
        text = text[:cut]
    return text[:PAPER_CHARS]


def call(cfg, system: str, user: str) -> str:
    from qlscout.agents.llm import _post

    payload = {"model": cfg.model, "temperature": 0.0, "max_tokens": cfg.max_tokens,
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if cfg.extra_body:
        payload.update(cfg.extra_body)
    r = _post(cfg, payload)
    return r["choices"][0]["message"].get("content") or ""


def md_review(m: dict, r: dict) -> str:
    L = [f"### {m['title']}", "",
         f"- key `{m['key']}` · {m['landing']} · relevance **{r.get('relevance')}** · eligible {r.get('eligible')} · "
         f"cited: {r.get('cited_key') or 'không'} · mục: {r.get('subsection')}",
         f"- **Tiêu chí:** {r.get('criteria')}", f"- **Tóm tắt:** {r.get('summary')}",
         f"- **Khác QLScout:** {r.get('difference')}", f"- **Rủi ro cho khẳng định:** {r.get('threat_to_claims')}"]
    L += [f"- **Đề xuất PP:** {s}" for s in r.get("method_suggestions") or []]
    L += [f"- **Đề xuất TN:** {s}" for s in r.get("experiment_suggestions") or []]
    if r.get("sentence_for_essay"):
        L.append(f"- **Câu cho 2.2:** {r['sentence_for_essay']}")
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="deepseek-v4-pro")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--all", action="store_true", help="also review the LLM 'unsure' records that have a full text")
    a = ap.parse_args()
    from qlscout import config
    from qlscout.agents.llm import LLMConfig, extract_json

    config.load_dotenv(str(HERE / ".env"))
    config.load_dotenv()
    os.environ["LLM_MODEL"] = a.model
    cfg = LLMConfig.from_env()
    if not cfg.api_key:
        raise SystemExit("no API key (DEEPSEEK_API_KEY)")

    with open(FT / "manifest.csv", newline="") as f:
        man = [m for m in csv.DictReader(f) if m["status"] == "ok" and (a.all or m["llm_decision"] == "include")]
    OUT.mkdir(parents=True, exist_ok=True)
    cache = OUT / "reviews.jsonl"
    done = {}
    if cache.exists():
        for line in cache.read_text().splitlines():
            d = json.loads(line)
            done[d["key"]] = d
    system = SYSTEM_TMPL.format(schema=SCHEMA, essay=essay_context())  # identical prefix: provider-side cache
    todo = [m for m in man if m["key"] not in done]
    print(f"review: {len(todo)} of {len(man)} works with {cfg.model}; essay context {len(system)} chars", flush=True)
    lock = threading.Lock()

    def one(m: dict) -> dict | None:
        text = body((FT / "txt" / f"{m['name']}.txt").read_text())
        user = f"WORK: {m['title']}\nLINK: {m['landing']}\n\n===== FULL TEXT =====\n{text}"
        for _ in range(2):
            try:
                return {"key": m["key"], "model": cfg.model, "review": extract_json(call(cfg, system, user))}
            except ValueError:
                continue
        return None

    with open(cache, "a") as f, ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(one, m): m for m in todo}
        for n, fu in enumerate(as_completed(futs), 1):
            m = futs[fu]
            try:
                d = fu.result()
            except RuntimeError as e:  # request rejected (key, balance): stop, keep what is done
                print(f"stopped: {str(e)[:200]}")
                ex.shutdown(cancel_futures=True)
                break
            if d is None:
                print(f"{n:3}/{len(todo)} unparsable  {m['title'][:70]}")
                continue
            with lock:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
                f.flush()
                done[d["key"]] = d
            r = d["review"]
            print(f"{n:3}/{len(todo)} {r.get('decision', '?'):13} rel={r.get('relevance')} {m['title'][:70]}", flush=True)

    by = {m["key"]: m for m in man}
    revs = [(by[k], d["review"]) for k, d in done.items() if k in by]
    order = ["add", "already_cited", "optional", "exclude"]
    revs.sort(key=lambda x: (order.index(x[1].get("decision")) if x[1].get("decision") in order else 9,
                             -(x[1].get("relevance") or 0)))
    synth_p = OUT / "synthesis.md"
    if revs and (not synth_p.exists() or not synth_p.read_text().strip() or todo):
        print("synthesis ...", flush=True)
        cfg.max_tokens = max(cfg.max_tokens, 32000)  # reasoning models spend much of the budget before answering
        text = call(cfg, SYNTH, json.dumps([{"title": m["title"], **r} for m, r in revs], ensure_ascii=False))
        if not text.strip():
            raise SystemExit("synthesis: empty answer (raise LLM_MAX_TOKENS)")
        synth_p.write_text(text)
    counts = {k: sum(r.get("decision") == k for _, r in revs) for k in order}
    L = ["# Review toàn văn các bài include (thô, chưa đưa vào tiểu luận)", "",
         f"Model: {cfg.model}. Bài có toàn văn và được LLM include ở bước sàng lọc: {len(man)}; đã review: {len(revs)}. "
         f"Quyết định: {counts}.", "",
         "Bài không tải được toàn văn chưa được review (xem data/fulltext/manifest.csv).", "",
         "## Tổng hợp", "", synth_p.read_text() if synth_p.exists() else "(chưa có)", "", "## Từng bài", ""]
    cur = None
    for m, r in revs:
        if r.get("decision") != cur:
            cur = r.get("decision")
            L += [f"## {cur}", ""]
        L.append(md_review(m, r))
    (OUT / "review.md").write_text("\n".join(L))
    print(f"done: {counts}; {OUT / 'review.md'}")


if __name__ == "__main__":
    main()
