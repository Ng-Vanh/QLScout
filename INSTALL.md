# Installing QLScout

## Requirements

| Component | Version | Needed for |
|---|---|---|
| Python | 3.11 or later (tested with 3.12) | everything |
| Python packages | none at run time (standard library only); `pytest>=7` for the tests | — |
| git | any recent version | fetching QLCoder's published results, preparing cases |
| CodeQL CLI | **2.27.4** (the version of every experiment; the bundle ships the JDK used for Java databases) | running QLScout (Levels 2 and 3 of [REPRODUCE.md](REPRODUCE.md)) |
| JDK | 17 (or the JDK in the CodeQL bundle) | Java databases |
| LLM endpoint | OpenAI-compatible; experiments used `deepseek-v4-flash` (and `deepseek-v4-pro` for one control) | the LLM variants only; QLScout-NoLLM needs none |

## Option A: Docker

```bash
docker build -t qlscout code/
docker run --rm qlscout            # recomputes every statistical test of the paper (Level 1)
```

The image pins CodeQL 2.27.4 and fetches QLCoder's published results at commit `b879ac2`.

## Option B: local install

```bash
cd code
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
python -m pytest -q tests/test_rgx.py                       # unit tests, no CodeQL needed

# CodeQL 2.27.4, for running the tool
curl -fsSL https://github.com/github/codeql-action/releases/download/codeql-bundle-v2.27.4/codeql-bundle-osx64.tar.gz | tar -xz -C "$HOME"
export CODEQL_PATH="$HOME/codeql/codeql"                    # use codeql-bundle-linux64 on Linux

# LLM variants only
export LLM_API_KEY=...                                      # never commit keys
export LLM_MODEL=deepseek-v4-flash                          # default; LLM_BASE_URL defaults to https://api.deepseek.com
```

QLCoder's published results are needed to compare and to score Java runs. Either run
`python -m qlscout.experiments fetch-baselines qlcoder` (network) or set `QLCODER_DIR` to a checkout of QLCoder at
commit `b879ac2`.

## Installations tested

| Machine | OS | Python | What was run | Result |
|---|---|---|---|---|
| Kaggle notebooks (every experiment of the paper) | Linux x86_64 | — | full runs: 6,811 run units, CodeQL 2.27.4 | all units harvested into `code/qlscout/experiments/results/` (snapshot of 03/12/2026) |
| Apple Silicon laptop, clean virtual environment | macOS 27.2.1 (arm64) | 3.12.13 | `pip install -e ".[dev]"`; `pytest tests/test_rgx.py`; Level 1 of [REPRODUCE.md](REPRODUCE.md) | 14/14 tests passed; regenerated `stats.json` identical byte for byte (17/12/2026) |
| Apple M-series laptop, CodeQL limited to one thread | macOS (arm64) | — | Level 2 of [REPRODUCE.md](REPRODUCE.md): the five CVEs of the release archive (`qlscout-repro.tar.gz`, release v1.0.0), `--no-llm`, CodeQL 2.27.4 | 5/5 outcomes as expected by `repro/install.py --check` (4 accepted, 1 refused with its certificate; 24–32 CodeQL runs and 2.5–5 minutes per case); these runs produced `code/repro/expected.json` (11/12/2026) |
