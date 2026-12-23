# QLScout artifact

Artifact of *QLScout: Verified, Explainable Synthesis of CodeQL Taint Queries from Security Fixes*. It contains the
tool, the benchmarks, the released logs of every experiment, the scripts that rebuild every number of the paper from
those logs, and a small reproduction package. License: MIT ([LICENSE](LICENSE)). Citation: [CITATION.cff](CITATION.cff).

| Badge | What supports it |
|---|---|
| Available | this repository (MIT) and its Zenodo archive (DOI in [CITATION.cff](CITATION.cff) once published) |
| Functional | Level 2: QLScout runs end to end on five CVEs from the shipped databases, with expected outcomes |
| Reproduced | Level 1: every statistical test and interval of the paper is recomputed from the released logs and matches `stats.json` byte for byte |

## Contents

| Path | Content |
|---|---|
| `code/qlscout/` | QLScout: RGX search, acceptance constraints, evidence tensor, Java and Python adapters, role agents and prompts |
| `code/qlscout/cases/` | benchmarks: D-test-J (201 Java CVEs), D-QLC (161), D-test-J60 (60), D-test-P (50 Python CVEs), development cases |
| `code/qlscout/experiments/` | baselines, run configurations, scoring, report and statistics scripts |
| `code/qlscout/experiments/results/` | released logs and aggregated results ([README](code/qlscout/experiments/results/README.md)) |
| `code/repro/` | small reproduction package: five CVEs, installer, expected outcomes ([README](code/repro/README.md)) |
| `code/tests/` | unit tests (no CodeQL) and end-to-end tests on toy repositories (need CodeQL) |
| `code/Dockerfile` | Python 3.12, CodeQL 2.27.4 (the version of every experiment), QLCoder's published results at the pinned commit |
| `paper/` | official paper (`QLScout-submission.pdf`, anonymous, 12 pages), long version with proofs (`QLScout-arxiv.pdf`), archived ISSTA 2027 version (`archive/`, not updated), LaTeX sources (`latex/`), course essay (`QLScout-M4.pdf`) |
| `slides/` | defense slides |
| `reference/` | PDFs of the directly compared works ([README](reference/README.md)) |

## Requirements

| Level | Needs | Time |
|---|---|---|
| 1. Statistics from the logs | Python 3.11+, standard library; git and network once, to fetch QLCoder's published results | minutes |
| 2. Run QLScout on five CVEs | Level 1, CodeQL 2.27.4, the archive `qlscout-repro.tar.gz` (68 MB, [release v1.0.0](https://github.com/Ng-Vanh/QLScout/releases/tag/v1.0.0)); no API key | about 20 minutes |
| 3. Full re-run | CodeQL 2.27.4, JDK 17, network, an OpenAI-compatible LLM endpoint for the LLM variants | about 8,200 machine-hours |

With Docker, `docker build -t qlscout code/` installs everything for Levels 1 and 2.

## Level 1: recompute the statistics of the paper

```bash
cd code
python -m qlscout.experiments fetch-baselines qlcoder        # QLCoder's published results, commit b879ac2
python -m qlscout.experiments.stats_report --out /tmp/stats.json
cmp /tmp/stats.json qlscout/experiments/results/stats.json   # identical
```

`stats_report` rebuilds the per-CVE Java outcome of every run from `results/kaggle_units.json` (the last final
outcome of each run and CVE; this reproduces the counts of `report_results.json` and `report_extras.json` exactly) and
computes:

| Paper | Key in `stats.json` |
|---|---|
| Wilson 95% intervals | `wilson` |
| RQ1: false accepts, effect of the checker on an agent (McNemar, Holm) | `rq_reliability` |
| RQ1: Python (Fisher) | `python_false_accepts_checker`, `python_precision_qlscout_vs_agent` |
| RQ2: success against published QLCoder results and against agents (McNemar, Holm) | `rq_success_vs_qlcoder_and_agents` |
| RQ2: answers of each stage of QLScout+Agent | `combination_stages` |
| RQ3: H6 label and renaming (Fisher), Python X2a rescoring | `h6_renaming`, `h6_renaming_java`, `x2a_python_rescored` |
| RQ4: ablations | `rq4_ablation` |
| RQ4: role of the LLM, check of the corollary, models on common CVEs, budgets | `rq5_llm`, `rq5_models`, `rq3_rq5_budget_roles` |
| Threats: results by CVE year (training-data contamination) | `by_cve_year` |

The aggregated tables (`report_results.json`, `report_extras.json`, `g3_final.json`) were produced by
`report.py`, `report_extras.py` and `g3_report.py` from the per-run directories of the batch jobs. With their CodeQL
databases these directories take about 44 GB and are not distributed; Level 3 regenerates them.

QLCoder, IRIS and CodeQL are compared through their **published** per-CVE results; they were not re-run.

## Level 2: run QLScout on five CVEs

```bash
cd code
python repro/install.py --archive /path/to/qlscout-repro.tar.gz
python -m qlscout run --cases repro/cases.json --no-llm
python repro/install.py --check
```

See [code/repro/README.md](code/repro/README.md). Unit tests: `python -m pytest -q tests/test_rgx.py` (no CodeQL);
`tests/test_pipeline.py` builds databases of toy repositories and needs CodeQL.

## Level 3: re-run the experiments

[code/README.md §4](code/README.md#4-reproducing-the-experiments) gives the command of every run (datasets, databases,
QLScout with and without the LLM, baselines, ablations, generalization). LLM outputs and wall-clock limits make
individual outcomes vary between runs; the paper reports this variation (RQ4).

## Known limitations

- The Python ground truth is built by a rule (non-test functions changed by the fix) that nearly coincides with the
  region used by the acceptance constraints, so Python precision is not independent evidence (paper, Threats to
  validity). The Java ground truth is the benchmark's.
- Paired tests cover Java only; per-CVE Python outcomes are not in the released logs, so Python uses Fisher tests.
- Runs that reach the wall-clock limit count as failures.
