from __future__ import annotations

import csv
import os

from .. import config

QLCODER = os.environ.get("QLCODER_DIR", os.path.join(config.ROOT, "work", "baselines", "qlcoder"))
R = os.path.join(QLCODER, "iclr-2026-results")

RESULTS = {"QLCoder": "QLCoder.csv", "IRIS": "IRIS.csv", "CodeQL": "CodeQL.csv"}
ABLATION = {"ClaudeCode": "ablations/ClaudeCode.csv", "QLCoder-NoAST": "ablations/QLCoder-NoAST.csv",
            "QLCoder-NoDocs": "ablations/QLCoder-NoDocs.csv", "QLCoder-NoLSP": "ablations/QLCoder-NoLSP.csv"}
ABLATION["QLCoder"] = ABLATION["QLCoder-NoAST"]  # the 20 ablation CVEs (full QLCoder rows come from QLCoder.csv)
CROSS_MODEL = {name: f"cross-model/{name}.csv" for name in (
    "Gemini-2.5-Flash-qlcoder", "Gemini-2.5-Flash-no-qlcoder", "Gemini-2.5-Pro-qlcoder", "Gemini-2.5-Pro-no-qlcoder",
    "Codex-5-minimal-qlcoder", "Codex-5-minimal-no-qlcoder", "Codex-5-medium-qlcoder", "Codex-5-medium-no-qlcoder",
    "Codex-gpt-oss-qlcoder", "Codex-gpt-oss-no-qlcoder")}
CROSS_MODEL["Claude-qlcoder"] = CROSS_MODEL["Gemini-2.5-Flash-qlcoder"]  # CVE list only; rows from QLCoder.csv

NOTES = {
    "QLCoder": "oracle in the loop (ground-truth feedback), Claude Code + MCP, CodeQL 2.22.2",
    "IRIS": "vulnerable version only: no fixed_* columns, Success undefined",
    "CodeQL": "default CodeQL query per CWE",
    "ClaudeCode": "Claude Code without the QLCoder framework",
}


def _bool(v):
    if v in ("TRUE", "True", "true", "1"):
        return True
    if v in ("FALSE", "False", "false", "0"):
        return False
    return v


def _num(v):
    if v in ("", None):
        return None
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return _bool(v)


def read(rel: str) -> list[dict]:
    return [{k: _num(v) for k, v in r.items()} for r in csv.DictReader(open(os.path.join(R, rel)))]


def cve_list(rel: str) -> list[str]:
    return [r["CVE ID"] for r in read(rel)]


def table() -> list[dict]:
    """Long table: one row per (method, CVE) with normalized columns; `Success` recomputed where both sides exist."""
    out = []
    files = {**RESULTS, **{k: v for k, v in ABLATION.items() if k != "QLCoder"},
             **{k: v for k, v in CROSS_MODEL.items() if k != "Claude-qlcoder"}}
    for method, rel in files.items():
        for r in read(rel):
            row = {"method": method, "source": rel, "cve": r.pop("CVE ID"), "cwe": r.pop("CWE ID", None)}
            row.update({k.replace(" ", "_"): v for k, v in r.items()})
            if "fixed_recall_method" in row and "vuln_recall_method" in row:
                row["Success_recomputed"] = bool(row["vuln_recall_method"] and not row["fixed_recall_method"])
            out.append(row)
    return out


def check_success() -> dict:
    """Verify Success == vuln_recall_method and not fixed_recall_method on every published row."""
    bad = [(r["method"], r["cve"]) for r in table() if "Success" in r and "Success_recomputed" in r
           and r["Success"] is not None and r["Success"] != r["Success_recomputed"]]
    return {"rows": len(table()), "mismatch": bad}
