from __future__ import annotations

import csv
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
QLCODER = os.environ.get("QLCODER_DIR", os.path.join(HERE, "..", "..", "work", "baselines", "qlcoder"))

# Dev split. Everything else in the Java benchmark is test.
DEV_JAVA = ["CVE-2016-9177", "CVE-2018-1000850", "CVE-2018-1002202", "CVE-2022-25173", "CVE-2021-41269",
            "CVE-2022-4963", "CVE-2022-45206", "CVE-2025-27526", "CVE-2025-52888", "CVE-2025-22233",
            "CVE-2025-48955", "CVE-2014-3576", "CVE-2016-5394", "CVE-2018-11762"]
SMOKE_JAVA = ["CVE-2018-9159"]

DEV_PYTHON = [
    {"cve": "CVE-2024-23334", "repo": "https://github.com/aio-libs/aiohttp", "fix_commits": ["1c335944d6a8b1298baf179b7c0b3069f10c514b"], "cwe": "CWE-22"},
    {"cve": "CVE-2022-24065", "repo": "https://github.com/cookiecutter/cookiecutter", "fix_commits": ["fdffddb31fd2b46344dfa317531ff155e7999f77"], "cwe": "CWE-77"},
    {"cve": "CVE-2023-27586", "repo": "https://github.com/Kozea/CairoSVG", "fix_commits": ["12d31c653c0254fa9d9853f66b04ea46e7397255"], "cwe": "CWE-918"},
    {"cve": "CVE-2022-24439", "repo": "https://github.com/gitpython-developers/GitPython", "fix_commits": ["2625ed9fc074091c531c27ffcba7902771130261", "e6108c7997f5c8f7361b982959518e982b973230"], "cwe": "CWE-94",
     "notes": "OSV lists the release commit 141cd651; the fix commits of PR #1521 are used instead (from git log)."},
    {"cve": "CVE-2023-0297", "repo": "https://github.com/pyload/pyload", "fix_commits": ["7d73ba7919e594d783b3411d7ddb87885aea782d"], "cwe": "CWE-94"},
    {"cve": "CVE-2022-34265", "repo": "https://github.com/django/django", "fix_commits": ["54eb8a374d5d98594b264e8ec22337819b37443c"], "cwe": "CWE-89",
     "notes": "OSV lists the release commit caad462f (version bump only); the main-branch fix commit is used instead (from git log)."},
]


def osv(cve: str) -> dict:
    try:
        with urllib.request.urlopen(f"https://api.osv.dev/v1/vulns/{cve}", timeout=30) as r:
            return json.load(r)
    except Exception:  # noqa: BLE001
        return {}


def advisory(cve: str) -> tuple[str, str]:
    d = osv(cve)
    text = ((d.get("summary") or "") + "\n" + (d.get("details") or "")).strip()
    cwes = (d.get("database_specific") or {}).get("cwe_ids") or []
    return text, (cwes[0] if cwes else "")


def norm_cwe(c: str) -> str:
    digits = "".join(ch for ch in c if ch.isdigit())
    return f"CWE-{int(digits)}" if digits else c


def java_cases(ids: list, split: str) -> list:
    rows = {r["cve_id"]: r for r in csv.DictReader(open(os.path.join(QLCODER, "data", "project_info.csv")))}
    out = []
    for cve in ids:
        r = rows[cve]
        text, _ = advisory(cve)
        out.append({"cve": cve, "lang": "java", "repo": r["github_url"], "fix_commits": r["fix_commit_ids"].split(";"),
                    "buggy_commit": r.get("buggy_commit_id", ""), "cwe": norm_cwe(r["cwe_id"]), "advisory": text, "split": split})
    return out


def python_cases(items: list, split: str) -> list:
    out = []
    for it in items:
        text, cwe = advisory(it["cve"])
        out.append({**it, "lang": "python", "buggy_commit": "", "cwe": it.get("cwe") or cwe, "advisory": text, "split": split})
    return out


def main() -> int:
    json.dump(java_cases(DEV_JAVA, "dev"), open(os.path.join(HERE, "dev_java.json"), "w"), indent=2)
    json.dump(java_cases(SMOKE_JAVA, "smoke"), open(os.path.join(HERE, "smoke_java.json"), "w"), indent=2)
    json.dump(python_cases(DEV_PYTHON, "dev"), open(os.path.join(HERE, "dev_python.json"), "w"), indent=2)
    rows = list(csv.DictReader(open(os.path.join(QLCODER, "data", "project_info.csv"))))
    test = [r["cve_id"] for r in rows if r["cve_id"] not in set(DEV_JAVA) | set(SMOKE_JAVA)]
    open(os.path.join(HERE, "test_java.txt"), "w").write("\n".join(test) + "\n")
    print(f"dev_java={len(DEV_JAVA)} smoke={len(SMOKE_JAVA)} dev_python={len(DEV_PYTHON)} test_java={len(test)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
