# Small reproduction package

Five development CVEs with their CodeQL databases and extracted facts. With them, QLScout can be run end to end
in its deterministic mode without cloning any repository, building any database, network access or an API key.

| CVE | Language | CWE | Project | Expected outcome (`--no-llm`) |
|---|---|---|---|---|
| CVE-2016-5394 | Java | CWE-79 (XSS) | apache/sling-org-apache-sling-xss | accepted (removal), 32 CodeQL runs |
| CVE-2021-41269 | Java | CWE-94 (code injection) | jmrozanec/cron-utils | accepted (removal), 27 runs |
| CVE-2022-25173 | Java | CWE-78 (OS command injection) | jenkinsci/workflow-cps-plugin | refused: every candidate pair violates S1 (too many alerts on the vulnerable version), 24 runs |
| CVE-2022-4963 | Java | CWE-89 (SQL injection) | folio-org/spring-module-core | accepted (removal), 27 runs |
| CVE-2024-23334 | Python | CWE-22 (path traversal) | aio-libs/aiohttp | accepted (guard, barrier `normpath`), 29 runs |

The refused case shows a refusal with its certificate (`result.json`, `residuals_open`). Each run took 2.5 to 5 minutes
on an Apple M-series laptop with CodeQL limited to one thread.

They are development cases: they were used to design QLScout, not to evaluate it, and are not in any test set.

## Files

| File | Content |
|---|---|
| `cases.json` | the five case definitions (same format as `qlscout/cases/*.json`) |
| `install.py` | unpacks the archive into the work directory, or checks finished runs against `expected.json` |
| `expected.json` | outcome of the deterministic run of each case with this code and CodeQL 2.27.4 |
| `SHA256SUMS` | checksum of the archive |
| `make_package.py` | how the archive was built (maintainers) |

The archive `qlscout-repro.tar.gz` (CodeQL databases, 68 MB) is too large for git. It is attached to the
GitHub release [v1.0.0](https://github.com/Ng-Vanh/QLScout/releases/tag/v1.0.0) (and will be in the Zenodo record).

## Use

```bash
cd code
python repro/install.py --archive /path/to/qlscout-repro.tar.gz   # checksum, then unpack into work/qlscout
python -m qlscout run --cases repro/cases.json --no-llm           # a few minutes per case
python repro/install.py --check                                   # outcomes against expected.json
python -m qlscout report --cases repro/cases.json                 # status, query, cost
```

Each case ends `accepted`, `refused` (with a certificate), `flagged` or `invalid`; the final query is in
`work/qlscout/<CVE>/query/Query.ql`, and `log.json` records every iteration, residual and decision. The search is
deterministic for a fixed seed, but CodeQL timeouts depend on the machine, so on a much slower machine a case may be
refused at the time limit; `--check` reports such a difference instead of failing silently.

To score the queries against the ground truth, fetch QLCoder's benchmark metadata first
(`python -m qlscout.experiments fetch-baselines qlcoder`), then run `python -m qlscout.eval --cases repro/cases.json --gt`. Ground truth exists for the four Java cases; the
Python ground truth file covers only the test set D-test-P.

The LLM mode (`run` without `--no-llm`, with `LLM_API_KEY` in `.env`) also needs the source trees, which the agents
read: run `python -m qlscout prepare --cases repro/cases.json` first, which clones the five repositories.
