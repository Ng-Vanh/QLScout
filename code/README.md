# QLScout

**Verified synthesis of CodeQL taint queries from security fixes by residual-guided search.**

Given a CVE and its fix commit, QLScout synthesizes a CodeQL taint query that reports the vulnerability on the
vulnerable version of the code and stays silent on the fixed version. Query synthesis is a search over a structured,
growing space of taint hypotheses (sources, sinks, propagation level, barriers). A language model, when one is used,
only proposes vocabulary that is grounded in facts extracted from the code. Every accepted query is verified with
real CodeQL runs on both versions.

The search algorithm, **RGX** (residual-guided expand-and-exploit), returns either a verified query or a structured
refusal certificate that explains why no query in the current hypothesis language explains the fix. RGX terminates,
improves its answer monotonically, and its correctness does not depend on the language model.

A two-stage combination, **QLScout+Agent**, keeps every answer of the search and hands only its refusals, with
their certificates, to a language-model agent whose queries must pass the same acceptance constraints.

Results reported in the accompanying paper (`../paper/QLScout-M4.pdf`):

| Method | Benchmark | CVEs solved | Correct among returned queries |
|---|---|---|---|
| QLScout+Agent | CWE-Bench-Java, CVEs with published QLCoder results | 69 % (QLCoder: 51 %) | 86.5 % |
| QLScout+Agent | new Python benchmark, 50 CVEs | 74 % | > 86 % |
| QLScout (search alone) | CWE-Bench-Java, 201 CVEs | 24–28 % | 86–94 % (depending on configuration) |
| QLScout (search alone) | new Python benchmark, 50 CVEs | — | 100 % (no false accept) |
| CodeQL security suite, patch signatures, LLM-written queries without a checker | same | — | 6–71 % |

QLScout also runs without any language model; when it uses one, it needs about a fifth of the tokens of a
query-writing agent. Supporting Python needed only a new language adapter. Its main limitation is the coverage of the
search alone on large repositories, where CodeQL time limits cause many refusals; QLScout+Agent recovers most of
them. The acceptance constraints alone raise the precision of a plain LLM agent from 71.4 % to 91.9 %.

Result snapshots (JSON) behind every table of the paper are in
[`qlscout/experiments/results/`](qlscout/experiments/results/).

---

## Contents

1. [Requirements](#1-requirements)
2. [Installation](#2-installation)
3. [Quick start](#3-quick-start)
4. [Reproducing the experiments](#4-reproducing-the-experiments)
5. [Configuration](#5-configuration)
6. [Outputs](#6-outputs)
7. [Code layout](#7-code-layout)
8. [Adding a language](#8-adding-a-language)
9. [Tests](#9-tests)
10. [Citation](#10-citation)

---

## 1. Requirements

| Component | Version used in the paper | Notes |
|---|---|---|
| Python | 3.12 | 3.11.4 or later. The core uses only the standard library. |
| CodeQL CLI bundle | 2.27.4 | The bundle with the standard query packs, from [github/codeql-action releases](https://github.com/github/codeql-action/releases). |
| JDK | 17 | Needed to build Java databases (`build-mode=none` still needs `javac`). Without one, the JDK shipped in the CodeQL bundle is used. |
| git | any recent | Clones the vulnerable repositories at the buggy and fixed commits. |
| LLM endpoint (optional) | `deepseek-v4-flash` in the paper | Any OpenAI-compatible chat API. Without a key, QLScout runs in its deterministic mode. |

Hardware: each CodeQL process gets up to 12 GB RAM by default, and two workers run in parallel. The paper's
experiments ran on 4-core machines with about 30 GB of RAM.

## 2. Installation

```bash
cd code
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # pytest only; the package itself has no third-party dependencies

# CodeQL: either put `codeql` on PATH, set CODEQL_PATH, or unpack the bundle into work/tools/codeql/
export CODEQL_PATH=/path/to/codeql/codeql
codeql version                      # CodeQL command-line toolchain release 2.27.4

cp .env.example .env                # optional: LLM endpoint and key
```

## 3. Quick start

The smoke case (`qlscout/cases/smoke_java.json`) is CVE-2018-9159, a path traversal in the Spark web framework:

```bash
python -m qlscout prepare --cases smoke_java.json          # clone, diff, build both CodeQL databases, extract facts
python -m qlscout run --cases smoke_java.json --no-llm     # RGX search without a language model
python -m qlscout report --cases smoke_java.json           # status, query, cost
```

The final query is in `work/qlscout/CVE-2018-9159/query/Query.ql`. To score it against the ground truth (QLCoder's
`fix_info.csv`, see §4.1):

```bash
python -m qlscout.eval --cases smoke_java.json --gt
```

## 4. Reproducing the experiments

All commands run from `code/`. Each method has its own run name (`--run`). Runs never share search state, and each
configuration has its own CodeQL result cache, so a cache hit never makes one configuration cheaper than another.

### 4.1 Benchmarks and baselines

```bash
python -m qlscout.experiments fetch-baselines   # QLCoder, IRIS, CWE-Bench-Java at pinned commits -> work/baselines/
python -m qlscout.experiments datasets          # rebuild every case file (no ground truth is read)
python -m qlscout.experiments published         # check and export QLCoder's published per-CVE results
```

The case files are already included in `qlscout/cases/`, so `datasets` is only needed to re-derive them:

| File | Set | Cases | Use |
|---|---|---|---|
| `dev_java.json`, `dev_python.json` | dev | 14 + 6 | Development and the `learn` step. Never used for reported numbers. |
| `test_java.json` | test | 201 | CWE-Bench-Java CVEs with a fix commit (main Java results) |
| `test_j60.json` | j60 | 60 | Stratified by CWE, seed 2026 (ablations and costly baselines) |
| `test_python.json` | testp | 50 | New Python benchmark from OSV PyPI advisories (`python -m qlscout.experiments python-cases`) |
| `test_qlc.json` | — | 161 | Intersection with QLCoder's published results |
| `qlabl20.json`, `qlxm20.json` | — | 20 + 20 | QLCoder's ablation and cross-model subsets |
| `smoke_java.json` | smoke | 1 | Installation check |

Ground truth for Java comes from QLCoder's `data/fix_info.csv` (fetched into `work/baselines/qlcoder`, or set
`QLCODER_DIR`). The Python ground truth is in `qlscout/experiments/data/gt_python.csv`. Ground truth is read only in
`qlscout/eval.py` and `qlscout/experiments/gt.py`, and only after a method has finished.

### 4.2 Prepare databases

```bash
python -m qlscout prepare --cases test_java.json test_python.json dev_java.json dev_python.json --jobs 2
```

Databases are keyed by repository and commit, so CVEs that share a commit share a database.

### 4.3 Main runs (RQ1, RQ2, RQ6)

```bash
# QLScout without and with the language model
python -m qlscout --run main_nollm run --cases test_java.json test_python.json --no-llm --fresh
python -m qlscout --run main_llm   run --cases test_java.json test_python.json --fresh

# score the final queries on both versions (T1)
python -m qlscout.eval --cases test_java.json test_python.json --run main_nollm --gt
python -m qlscout.eval --cases test_java.json test_python.json --run main_llm   --gt
```

`--cve CVE-...` restricts any command to some cases. A run resumes from its saved state unless `--fresh` is given.

### 4.4 Baselines

| Id | Method | How to run |
|---|---|---|
| B1 | CodeQL `security-extended` suite | `python -m qlscout.experiments baseline B1 --cve <CVEs>` |
| B3 | QLCoder (published per-CVE results) | `python -m qlscout.experiments compare-published --run main_llm --set test` |
| B4 | LLM agent with diff and CodeQL access | `python -m qlscout.experiments baseline B4 --cve <CVEs>` |
| B5 | Patch signature query | `python -m qlscout.experiments baseline B5 --cve <CVEs>` |
| B6 | Minimal RGX | `--run b6` with the flags of `REGISTRY["B6"]` in `experiments/baselines.py` |
| B7 | Blind generator (random scheduler, 3 seeds) | `--run b7_s1 run --no-llm --set scheduler=random --set seed=1` |
| B9 | One-shot LLM query | `python -m qlscout.experiments baseline B9 --cve <CVEs>` |
| B10 | LLM agent + QLScout's acceptance checks (LLM-Agent+Check) | `python -m qlscout.experiments baseline B10 --cve <CVEs>` |
| B12 | **QLScout+Agent**: QLScout first, B10 on its refusals with the refusal certificate (needs a `main_llm` run) | `python -m qlscout.experiments baseline B12 --cve <CVEs>` |
| B12b | Same as B12 without the certificate | `python -m qlscout.experiments baseline B12b --cve <CVEs>` |

Every configuration of the paper, including its case sets and `--set` flags, is listed as data in
`qlscout/experiments/configs.py`. For example, ablation A1 is
`python -m qlscout --run abl_a1 run --cases dev_java.json dev_python.json test_j60.json --no-llm --fresh --set use_hard_prune=false`.

### 4.5 Ablations (RQ4), cost (RQ3) and role of the LLM (RQ5)

| Run | Flags | Question |
|---|---|---|
| `abl_a1` | `use_hard_prune=false` | value of provable pruning |
| `abl_a2` | `use_frontier=false` | value of residual-guided frontier expansion |
| `abl_a6c` | `descend=false descend_exact=false` | value of barrier descent |
| `abl_a7l1`, `abl_a7l2` | `level_max=1`, `level_max=2` | propagation levels |
| `abl_a13` | `frontier_r3_sources=false` | repository-specific sources |
| `x3_b10_nollm`, `x3_b20_nollm`, `x3_b80_nollm` | `budget=10/20/80` | anytime behaviour |
| `l7_small_r*`, `l7_strong_r*` | `LLM_MODEL=...` | model size, 3 repetitions each |

### 4.6 Generalization (RQ2, G3)

The accepted queries are run unchanged (`qlscout/experiments/generalize.py`):

```bash
python -m qlscout.experiments.generalize x2a --runs main_llm b4 b10 --cve CVE-...   # renaming invariance
python -m qlscout.experiments.generalize x2b --runs main_llm b4 b10 --cve CVE-...   # later release / reverted fix
python -m qlscout.experiments.generalize x2c --runs - --cve TARGET-CVE --sources CVE-A:main_llm CVE-B:b10  # other projects
```

X2a renames every identifier declared in the repository and rebuilds the databases; X2b checks cleanliness on a
release at least 6 months after the fix and regression on the first release with the fix reverted; X2c runs the
query of one CVE on the vulnerable version of every other CVE with the same CWE. The G3 numbers in the paper are
preliminary: a second run with the corrected renaming and release choice is in progress.

### 4.7 Tables and statistics

```bash
python -m qlscout.experiments compare --runs main_llm main_nollm b6 b1 b5 b9 --set test   # McNemar + Holm vs the first run
python -m qlscout.experiments compare-published --run main_llm --set test                 # against QLCoder, IRIS, Claude Code
python -m qlscout.experiments.report                                                      # every number of the paper -> work/report/results.json
```

The statistics are exact McNemar tests with Holm correction, bootstrap confidence intervals, and Wilcoxon
signed-rank tests (`qlscout/experiments/stats.py`). Missing results count as failures.

### 4.8 Batch jobs

To run on remote machines, `python -m qlscout.experiments job --spec SPEC.json` runs one job spec. A `db` job builds
and archives the databases of a shard of cases. A `run` job unpacks the databases and runs a list of configurations
from `configs.py` on them. Outputs go to `$QLSCOUT_OUT` (default `work/jobs/out`), and inputs from earlier jobs are
read from `$QLSCOUT_INPUTS` (default `work/jobs/in`).

## 5. Configuration

**Search parameters.** `qlscout/params.json` holds every limit of the search: budget in CodeQL evaluations,
iterations, timeouts, ablation switches, seed. Override them per run with `--set key=value` or `--params FILE`.
Each `result.json` records the parameters it ran with.

**Environment** (`.env` in `code/` is read automatically):

| Variable | Meaning |
|---|---|
| `CODEQL_PATH` | path to the `codeql` executable |
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | OpenAI-compatible endpoint for the role agents and LLM baselines |
| `LLM_MAX_TOKENS`, `LLM_REASONING_EFFORT`, `LLM_STRICT` | optional LLM settings |
| `QLSCOUT_WORK` | work directory (default `code/work/qlscout`) |
| `QLSCOUT_RUN` | run name (same as `--run`) |
| `QLSCOUT_RAM` | MB of RAM per CodeQL process |
| `QLCODER_DIR` | QLCoder checkout providing the Java ground truth (default `work/baselines/qlcoder`) |

## 6. Outputs

Per case, in `work/qlscout/<CVE>/` (or `work/qlscout/<CVE>/runs/<run>/` for a named run):

| File | Content |
|---|---|
| `case.json`, `diff.patch`, `prepared.json` | case, fix diff, database paths |
| `facts/` | extracted facts per version (changed callables, check sites, calls, frontier) |
| `space.json` | hypothesis space (atoms and forms) |
| `evidence.jsonl` | evidence tensor: every evaluated (source, sink, barrier) combination |
| `state.json`, `log.json` | search state (for resuming) and per-iteration log |
| `agents.jsonl` | prompts, answers and token usage of the role agents |
| `result.json` | `accepted` with the query and its explanation, or `refused` with the refusal certificate |
| `query/` | final CodeQL pack: `Query.ql`, `Spec.qll`, `RepoModel.qll`, `QsLib.qll`, `Switches.qll` |
| `gt.json` | T1 score against ground truth (written by `qlscout.eval --gt`) |

## 7. Code layout

```
code/
├── qlscout/
│   ├── cli.py            command line: prepare, run, learn, learn-priors, report
│   ├── config.py         paths and defaults
│   ├── prepare.py        clone, export trees, diff, CodeQL databases (keyed by commit)
│   ├── diff.py           changed region of the fix
│   ├── codeql.py         CodeQL process wrapper with result cache and RAM/thread limits
│   ├── facts.py          fact extraction per database
│   ├── model.py          atoms, candidates, residuals, hypothesis space
│   ├── space.py          generation of atoms from knowledge, facts and agents
│   ├── evidence.py       evidence tensor: one CodeQL run evaluates all (source, sink) pairs of a barrier batch
│   ├── exploit.py        acceptance constraints, barrier relax and descent, generalization, verification
│   ├── analysis.py       residuals, frontier of the changed region, level certificates, provable pruning
│   ├── generators.py     expansion candidates from rules, frontier and agents
│   ├── scheduler.py      candidate scoring, UCB, knapsack batch selection, credit assignment
│   ├── budget.py         budget ledger with verification reserve
│   ├── search.py         RGX driver
│   ├── params.py/.json   search parameters
│   ├── eval.py           ground-truth scoring (the only reader of ground truth)
│   ├── lang/             language adapters (Java, Python) and the form registry
│   ├── knowledge/        bug classes, per-language vocabulary, form grammar
│   ├── agents/           role agents (Analyst, Modeler, Proposer), tools, deterministic policy, LLM client
│   ├── prompts/          prompts of the role agents
│   ├── cases/            benchmark case files and the builder of the dev/test split
│   └── experiments/      datasets, baselines, metrics, statistics, reports, batch jobs
└── tests/                unit tests and end-to-end tests on toy Java/Python repositories
```

## 8. Adding a language

1. `qlscout/knowledge/lang/<lang>.json`: imports, source threat models, sink kinds (QL formulas over `n`) and
   test-path markers.
2. `qlscout/lang/<lang>.py`: the QL library that defines the shared predicate names (`inDelta`, `siteOp`,
   `siteConst`, `siteMode`, `qsCondBarrier`, `qsCallBarrier`, `qsTransform`, `qsConfigured`, `qsT1`, `qsT2`,
   `qsLoc`, ...), the extraction queries (including the frontier facts `callgraph`, `delta_params`, `delta_checks`,
   `module_calls`, `field_writes`, `field_inits`), the form primitives listed in `knowledge/forms.json`,
   `qsDeltaUnit`, `inDeltaArg` and `api_body()`.
3. Register the adapter in `qlscout/lang/__init__.py`.

The search, the agents and the bug-class knowledge do not change.

## 9. Tests

```bash
python -m pytest -q tests/
```

`tests/test_rgx.py` contains unit tests of the search components and needs no CodeQL. The end-to-end tests in
`tests/test_pipeline.py` build databases for small toy repositories and need a working CodeQL CLI (`CODEQL_PATH`).
They are skipped when CodeQL is not found.

## 10. Citation

```bibtex
@misc{qlscout2026,
  title  = {{QLScout}: Verified Synthesis of {CodeQL} Taint Queries from Security Fixes by Residual-Guided Search},
  author = {Nguyen, Viet Anh and Luong, Manh Tu and Nguyen, Quang Huy and Trinh, Van Hau and
            Trinh, Quoc Vuong and Nguyen, Dinh Hieu and Vo, Nguyen Hoang},
  year   = {2026},
  note   = {Hanoi University of Science and Technology}
}
```
