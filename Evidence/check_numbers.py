"""Check that the numbers in the essay, the paper versions and the slides match the released result files.

Values are recomputed from code/qlscout/experiments/results/*.json (Wilson intervals are recomputed here, not copied),
then compared with
  (1) the main result table (tab:rq1) of the paper, the ISSTA version, the essay, and the slide table T43;
  (2) the headline claims of the abstracts, introductions, conclusions and slides.
Every check prints OK, DIFF (number found but different) or MISSING (pattern not found). Exit status 1 if any check
fails.

Usage, from the repository root:  python Evidence/check_numbers.py
"""
from __future__ import annotations

import json
import math
from decimal import ROUND_HALF_UP, Decimal
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES = os.path.join(ROOT, "code", "qlscout", "experiments", "results")
R = json.load(open(os.path.join(RES, "report_results.json")))
X = json.load(open(os.path.join(RES, "report_extras.json")))
S = json.load(open(os.path.join(RES, "stats.json")))

P_BODY = "paper/latex/body.tex"
P_ABS = "paper/latex/abstract.tex"
I_BODY = "paper/latex/issta/body.tex"
I_ABS = "paper/latex/issta/abstract.tex"
E_ABS = "paper/essay/Chapter/0_3_abstract.tex"
E_INTRO = "paper/essay/Chapter/1_Introduction.tex"
E_EXP = "paper/essay/Chapter/4_Experiment_evaluation.tex"
E_CONTRIB = "paper/essay/Chapter/5_Solution_contribution.tex"
E_CONC = "paper/essay/Chapter/6_Conclusion.tex"
SLIDES = "slides/source/build_slides.py"

results: list[tuple[str, str, str]] = []  # (status, check, detail)


def text(path: str) -> str:
    return open(os.path.join(ROOT, path), encoding="utf-8").read()


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def pct(x: float, nd: int = 1) -> str:
    """Percentage rounded half up, as in the documents (82/160 = 51.25 -> 51.3)."""
    q = Decimal(repr(round(100 * x, 9))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    return f"{q:.{nd}f}"


def ipct(x: float) -> str:
    return pct(x, 0)


# ---------------------------------------------------------------------------------------------------------------
# rows of the main table: method -> counts
def row(d: dict, qlc: int | None = None) -> dict:
    n, acc, succ, fa = d["n"], d["accepted"], d["success"], d["false_accepts"]
    q = d.get("qlcoder_success") if qlc is None else qlc
    return {"n": n, "acc": acc, "succ": succ, "fa": fa, "qlc": q}


QLC = {
    "QLScout": row(R["rq1_matched"]["main_llm"]),
    "QLScout-NoLLM": row(R["rq1_matched"]["main_nollm"]),
    "QLScout-Min": row(R["rq1_matched"]["b6"]),
    "CodeQL-SE": row(R["rq1_matched"]["b1"]),
    "PatchSig": row(R["rq1_matched"]["b5"]),
    "LLM-OneShot": row(R["rq1_matched"]["b9"]),
    "QLScout+Agent": row(X["hybrid_java"]),
}
J60 = {
    "QLScout": row(R["rq1_common_agents"]["main_llm"], X["j60_common"]["qlcoder"]),
    "LLM-Agent": row(R["rq1_matched"]["b4"]),
    "LLM-Agent+Check": row(R["rq1_matched"]["b10"]),
    "QLScout+Agent": row(X["j60_common"]["b12"], X["j60_common"]["qlcoder"]),
}


def expected_paper(r: dict) -> list[str]:
    """Columns of tab:rq1 in the paper: n, Acc., Succ. [lo, hi], Prec. [lo, hi], FA."""
    slo, shi = wilson(r["succ"], r["n"])
    plo, phi = wilson(r["succ"], r["acc"])
    return [str(r["n"]), str(r["acc"]), pct(r["succ"] / r["n"]), ipct(slo), ipct(shi),
            pct(r["succ"] / r["acc"]), ipct(plo), ipct(phi), str(r["fa"])]


def expected_essay(r: dict) -> list[str]:
    """Columns of tab:rq1 in the essay: CVEs, Accept %, Success [lo, hi], Prec. [lo, hi], FA %, QLCoder %."""
    e = expected_paper(r)
    acc = pct(r["acc"] / r["n"])
    acc = "100" if acc == "100.0" else acc
    return [e[0], acc, *e[2:8], pct(r["fa"] / r["n"]), pct(r["qlc"] / r["n"])]


def nums(s: str) -> list[str]:
    s = re.sub(r"\\(textbf|tool|combo|scriptsize|ci)\b", " ", s)
    return re.findall(r"\d+(?:\.\d+)?", s)


def check_row(check: str, found: list[str] | None, exp: list[str]) -> None:
    if found is None:
        results.append(("MISSING", check, "row not found"))
    elif found != exp:
        results.append(("DIFF", check, f"doc {found} vs results {exp}"))
    else:
        results.append(("OK", check, " ".join(exp)))


def table_rows(path: str, label: str) -> list[str]:
    t = text(path)
    i = t.index(f"\\label{{{label}}}")
    j = t.index("\\end{tabular}", i)
    return [ln for ln in t[i:j].splitlines() if "&" in ln and "\\textbf{Method}" not in ln]


def paper_table(path: str) -> None:
    rows = table_rows(path, "tab:rq1")
    names = {"QLScout": r"^\\tool\s*&", "QLScout-NoLLM": r"^\\tool-NoLLM", "QLScout-Min": r"^\\tool-Min",
             "CodeQL-SE": r"^CodeQL-SE", "PatchSig": r"^PatchSig", "LLM-OneShot": r"^LLM-OneShot",
             "QLScout+Agent": r"^\\combo", "LLM-Agent": r"^LLM-Agent\s*&", "LLM-Agent+Check": r"^LLM-Agent\+Check"}
    mid = next(i for i, ln in enumerate(rows) if ln.strip().startswith("\\tool") and i > 0
               and rows[i].split("&")[1].strip() == "49")
    for part, data in (("D-QLC", QLC), ("J60", J60)):
        block = rows[:mid] if part == "D-QLC" else rows[mid:]
        for m, r in data.items():
            ln = next((x for x in block if re.search(names[m], x.strip())), None)
            check_row(f"{path} tab:rq1 {part} {m}", nums(ln.split("&", 1)[1]) if ln else None, expected_paper(r))
        q = next((x for x in block if x.strip().startswith("QLCoder")), None)
        r = data["QLScout+Agent"] if part == "D-QLC" else data["QLScout"]
        lo, hi = wilson(r["qlc"], r["n"])
        check_row(f"{path} tab:rq1 {part} QLCoder (published)", nums(q.split("&", 1)[1]) if q else None,
                  [str(r["n"]), pct(r["qlc"] / r["n"]), ipct(lo), ipct(hi)])


def essay_table() -> None:
    rows = table_rows(E_EXP, "tab:rq1")
    data = {**QLC, "LLM-Agent": J60["LLM-Agent"], "LLM-Agent+Check": J60["LLM-Agent+Check"]}
    for m, r in data.items():
        pat = re.escape(m) + r"\}?\s*&"
        ln = next((x for x in rows if re.search(r"^(\\textbf\{)?" + pat, x.strip())), None)
        check_row(f"{E_EXP} tab:rq1 {m}", nums(ln.split("&", 1)[1]) if ln else None, expected_essay(r))


def slide_table() -> None:
    t = text(SLIDES)
    i = t.index("T43 = {")
    j = t.index("}", t.index("LLM-Agent+Check", i))
    block = t[i:j]
    data = {**QLC, "LLM-Agent": J60["LLM-Agent"], "LLM-Agent+Check": J60["LLM-Agent+Check"]}
    for m, r in data.items():
        mm = re.search(r'"' + re.escape(m) + r'":\s*\(([^)]*)\)', block)
        e = expected_essay(r)
        exp = [e[1], e[2], e[5], e[8], e[9]]  # accept %, success, precision, FA %, QLCoder %
        found = [str(float(x)) if "." not in x else x for x in re.findall(r"[\d.]+", mm.group(1))] if mm else None
        exp = [x if "." in x else f"{x}.0" for x in exp]
        check_row(f"{SLIDES} T43 {m}", found, exp)


# ---------------------------------------------------------------------------------------------------------------
PCT = r"{v}(\\?%| percent)"


# headline claims: (name, value, [(file, regex with {v})])
def claims() -> list[tuple[str, str, list[tuple[str, str]]]]:
    rel = S["rq_reliability"]["false accepts: LLM-Agent+Check vs LLM-Agent (J60-49)"]
    h6 = S["h6_renaming"]
    comb = S["combination_stages"]
    llm = S["rq5_llm"]
    b10 = S["rq3_rq5_budget_roles"]["x3_b10_nollm"]
    q, j, c = QLC["QLScout"], J60["QLScout"], QLC["QLScout+Agent"]
    qlo, qhi = wilson(q["succ"], q["acc"])
    jlo, jhi = wilson(j["succ"], j["acc"])
    agent = J60["LLM-Agent"]
    gain = 100 * (c["succ"] - c["qlc"]) / c["n"]
    fa = rf"{rel['b_count']}\s*(to|\$\\to\$|→)\s*{rel['a_count']}"
    ph = f"{rel['p_holm']:.3f}"
    return [
        ("precision D-QLC", pct(q["succ"] / q["acc"]),
         [(f, PCT) for f in (P_BODY, P_ABS, I_BODY, I_ABS, E_ABS, E_EXP, E_CONTRIB, E_CONC, SLIDES)]),
        ("precision D-QLC CI", f"{ipct(qlo)}–{ipct(qhi)}",
         [(P_BODY, r"CI\s*" + ipct(qlo) + "--" + ipct(qhi)), (SLIDES, r"CI " + ipct(qlo) + "–" + ipct(qhi))]),
        ("precision J60", pct(j["succ"] / j["acc"]),
         [(f, PCT) for f in (P_BODY, P_ABS, I_BODY, I_ABS, E_ABS, E_EXP, SLIDES)]),
        ("precision J60 CI", f"{ipct(jlo)}–{ipct(jhi)}", [(P_BODY, r"CI\s*" + ipct(jlo) + "--" + ipct(jhi))]),
        ("precision LLM-Agent", pct(agent["succ"] / agent["acc"]),
         [(f, PCT) for f in (P_BODY, P_ABS, I_BODY, I_ABS, E_ABS, E_EXP, SLIDES)]),
        ("checker false accepts", f"{rel['b_count']} → {rel['a_count']}",
         [(f, fa) for f in (P_BODY, P_ABS, I_BODY, I_ABS, E_ABS, E_INTRO, E_EXP, E_CONTRIB, E_CONC, SLIDES)]),
        ("checker p_Holm", ph, [(f, r"p_H\s*=\s*" + re.escape(ph)) for f in (P_BODY, P_ABS, I_BODY, I_ABS, E_EXP)]),
        ("H6 renaming", f"{ipct(h6['H6=true']['p'])}% vs {ipct(h6['H6=false']['p'])}%",
         [(f, ipct(h6["H6=true"]["p"]) + r"\\?%.{0,120}?" + ipct(h6["H6=false"]["p"]) + r"\\?%")
          for f in (P_BODY, P_ABS, I_BODY, I_ABS, E_EXP, SLIDES)]),
        ("combination success", pct(c["succ"] / c["n"]),
         [(f, r"{v}\\?%") for f in (P_BODY, I_BODY, E_EXP, E_CONTRIB, SLIDES)]),
        ("QLCoder published", pct(c["qlc"] / c["n"]), [(f, r"{v}\\?%") for f in (P_BODY, I_BODY, E_EXP, SLIDES)]),
        ("combination gain", f"+{gain:.1f}", [(f, r"\+?\$?\+?{v}") for f in (P_BODY, I_BODY, E_EXP, E_CONTRIB, E_CONC)]
         + [(SLIDES, r"\+" + f"{gain:.1f}".replace(".", ","))]),
        ("search share", ipct(comb["search_share_of_success"]),
         [(f, r"{v}\\?%") for f in (P_BODY, P_ABS, I_BODY, I_ABS, E_EXP, SLIDES)]),
        ("LLM gained/lost", f"{llm['only_a']} / {llm['only_b']}",
         [(P_BODY, rf"solves {llm['only_a']} CVEs it does not solve without and loses {llm['only_b']}")]),
        ("LLM gained p", f"{llm['p']:.2f}", [(P_BODY, r"p\s*=\s*{v}")]),
        ("budget 10 runs", f"{b10['a_count']} vs. {b10['b_count']}",
         [(P_BODY, rf"{b10['a_count']} vs\.\\? {b10['b_count']}"), (E_EXP, rf"{b10['a_count']} against {b10['b_count']}")]),
    ]


def check_claims() -> None:
    for name, v, locs in claims():
        for f, pat in locs:
            pat = pat.replace("{v}", re.escape(v))
            ok = re.search(pat, text(f), flags=re.S) is not None
            results.append(("OK" if ok else "MISSING", f"{f} {name}", v))


def main() -> None:
    paper_table(P_BODY)
    paper_table(I_BODY)
    essay_table()
    slide_table()
    check_claims()
    bad = [r for r in results if r[0] != "OK"]
    for st, ch, det in results:
        if st != "OK" or "-v" in sys.argv:
            print(f"{st:8} {ch}: {det}")
    print(f"\n{len(results) - len(bad)}/{len(results)} checks OK")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
