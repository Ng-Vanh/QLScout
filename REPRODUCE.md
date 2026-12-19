# Reproducing the results

Three levels, from minutes to the full experiment. Installation: [INSTALL.md](INSTALL.md). Provenance of every result
file: [Evidence/PROVENANCE.md](Evidence/PROVENANCE.md).

| Level | What it reproduces | Needs | Time |
|---|---|---|---|
| 1 | every statistical test and interval of the paper, from the released logs | Python 3.11+, QLCoder's published results | minutes |
| 2 | QLScout end to end on five CVEs, with expected outcomes | Level 1 + CodeQL 2.27.4 + the archive `qlscout-repro.tar.gz` (68 MB, release v1.0.0); no API key | about 20 minutes |
| 3 | every run of the paper | CodeQL 2.27.4, JDK 17, network, an LLM endpoint for the LLM variants | about 8,200 machine-hours |

## Level 1: recompute the statistics from the released logs

```bash
cd code
python -m qlscout.experiments fetch-baselines qlcoder        # or: export QLCODER_DIR=/path/to/qlcoder@b879ac2
python -m qlscout.experiments.stats_report --out /tmp/stats.json
cmp /tmp/stats.json qlscout/experiments/results/stats.json   # identical
```

Then check that the documents report these numbers, and measure the overlap of the Java ground truth with the changed
region:

```bash
cd ..
python Evidence/check_numbers.py                             # tables and headline claims vs. result files
python Evidence/scripts/gt_overlap_java.py --qlcoder /path/to/qlcoder --out Evidence/data   # needs gh CLI
```

`stats_report` rebuilds the per-CVE Java outcome of every run from `results/kaggle_units.json`. The aggregated tables
(`report_results.json`, `report_extras.json`, `g3_final.json`) come from the per-run directories (about 44 GB with
databases, not distributed); only Level 3 regenerates them.

## Level 2: run QLScout on five CVEs

```bash
cd code
python repro/install.py --archive /path/to/qlscout-repro.tar.gz
python -m qlscout run --cases repro/cases.json --no-llm
python repro/install.py --check                              # compares with the expected outcomes
```

Details: [code/repro/README.md](code/repro/README.md). End-to-end tests on toy repositories: `python -m pytest -q
tests/test_pipeline.py` (needs CodeQL).

## Level 3: re-run the experiments

[code/README.md §4](code/README.md#4-reproducing-the-experiments) gives the command of every run. The configuration of
each run (`main_llm`, `b4`, `abl_c1`, …) is in `code/qlscout/experiments/configs.py`; the table in
[Evidence/PROVENANCE.md §2](Evidence/PROVENANCE.md) maps each run to its name in the paper.

Expected variation: LLM outputs and wall-clock limits make individual outcomes vary between runs. The paper measures it
(three runs per LLM configuration: 27/30 and 25/26 identical outcomes).

## LLM: model, cost, live and replay

| Item | Status |
|---|---|
| Model and settings | `deepseek-v4-flash`, temperature 0, at most 8,000 tokens per answer (`qlscout/agents/llm.py`); `deepseek-v4-pro` for the `l7_strong` control |
| Prompts | `code/qlscout/prompts/` |
| Tokens | median per accepted case in `report_results.json` (`rq3_cost`) |
| Number of calls and API cost | 78,285 calls, 149.21 USD for the whole project (development and every LLM run), from the provider's usage export: [Evidence/LLM_USAGE.md](Evidence/LLM_USAGE.md) |
| Live mode | default when `LLM_API_KEY` is set |
| Replay mode | **not available**: LLM answers were not recorded during the experiments, so LLM runs cannot be replayed offline. QLScout-NoLLM (`--no-llm`) needs no endpoint; its outcomes can still vary with the wall-clock limit. |
