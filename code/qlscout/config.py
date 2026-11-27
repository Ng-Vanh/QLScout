from __future__ import annotations

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("QLSCOUT_WORK", os.path.join(ROOT, "work", "qlscout"))
KNOWLEDGE = os.path.join(PKG, "knowledge")
PROMPTS = os.path.join(PKG, "prompts")
CASES = os.path.join(PKG, "cases")


def default_codeql() -> str:
    env = os.environ.get("CODEQL_PATH")
    if env:
        return env
    bundled = os.path.join(ROOT, "work", "tools", "codeql", "codeql")
    return bundled if os.path.isfile(bundled) else "codeql"


def load_dotenv(path: str = os.path.join(ROOT, ".env")) -> None:
    if not os.path.isfile(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


RUN = os.environ.get("QLSCOUT_RUN", "")  # name of the run; separates the search state of different modes


def case_dir(cve: str) -> str:
    """Shared per-case data: inputs, diff, databases metadata, facts."""
    return os.path.join(WORK, cve)


def run_dir(cve: str) -> str:
    """Per-run search state: evidence, atoms, agent logs, result, final query."""
    d = os.path.join(WORK, cve, "runs", RUN) if RUN else os.path.join(WORK, cve)
    os.makedirs(d, exist_ok=True)
    return d
