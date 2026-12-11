# QLScout

Verified, explainable synthesis of CodeQL taint queries from security fixes.

QLScout turns a CVE fix into a CodeQL query that reports the flaw on the vulnerable version and stays silent on the
fixed one. It searches a growing lattice of taint specifications. A query is accepted only if real analyzer runs
show that its barrier causes the silence on the fixed version and discriminates the weak check it replaced; no
ground truth is used. QLScout+Agent hands only the refusals of the search, with their certificates, to an LLM
agent checked by the same constraints.

| Folder | Content |
|---|---|
| [`code/`](code/) | Source code, benchmarks, released results, tests, Dockerfile and reproduction instructions ([code/README.md](code/README.md)) |
| [`code/repro/`](code/repro/) | Small reproduction package: five CVEs with their CodeQL databases |
| [`paper/`](paper/) | Paper ([paper/README.md](paper/README.md)): submission (`QLScout-submission.pdf`, anonymous), long version with proofs (`QLScout-arxiv.pdf`), ISSTA 2027 version (`QLScout-ISSTA2027.pdf`), LaTeX sources (`latex/`), course essay (`QLScout-M4.pdf`) |
| [`slides/`](slides/) | Defense slides (`QLScout_defense_final`) and their generator (`source/`) |
| [`reference/`](reference/) | Directly compared works |
| [`REVIEW_RESPONSE.md`](REVIEW_RESPONSE.md) | How each item of the lecturer's review was addressed (in Vietnamese) |
| [`ARTIFACT.md`](ARTIFACT.md) | How to check the results: statistics from the logs, QLScout on five CVEs, full re-run |

License: MIT. Citation: [CITATION.cff](CITATION.cff).

Group M4, Master of Computer Science, Hanoi University of Science and Technology.
Lecturer and corresponding author: Assoc. Prof. Dr. Huỳnh Quyết Thắng.
