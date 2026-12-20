# Paper

| File | Content |
|---|---|
| `QLScout-submission.pdf` | conference version, anonymous, 12 pages (ACM `sigconf`) |
| `QLScout-arxiv.pdf` | long version with named authors and the full appendix (proofs), for arXiv |
| `QLScout-ISSTA2027.pdf` | ISSTA 2027 version, anonymous (ACM `acmsmall`, PACMSE), proofs in the appendix |
| `QLScout-M4.pdf` | course essay (125 pages), revised after the review; Section 2.2 reports the literature search with a PRISMA 2020 flow (48 included works) |
| `latex/` | LaTeX sources of the three paper versions (below) |
| `essay/` | LaTeX sources of the essay (HUST SoICT template); build with `sh build.sh` |

## LaTeX sources (`latex/`)

The three paper versions share one set of figures, macros and references. Build any version from its own folder
with `latexmk -pdf <file>.tex` (TeX Live or TinyTeX with `acmart`).

| Version | Main file | Format | Length | Use |
|---|---|---|---|---|
| Conference, generic | `latex/paper.tex` → `QLScout-submission.pdf` | ACM `sigconf`, two columns, `review,anonymous` | 12 pages incl. references; proofs not included | double-blind venues with a 10–12 page limit |
| Long, arXiv | `latex/arxiv.tex` → `QLScout-arxiv.pdf` | ACM `sigconf,nonacm`, named authors | 15 pages; full appendix | arXiv (cs.CR, cross-list cs.SE, cs.PL) and the artifact |
| ISSTA 2027 | `latex/issta/issta.tex` → `QLScout-ISSTA2027.pdf` | ACM `acmsmall,screen,review,anonymous` (PACMSE) | **18.5 pages counted by the ISSTA rule (body + appendix, without Data Availability and references): over the 18-page limit since the theory audit of 17/12/2026; about 0.5 page must be cut before submission** | ISSTA 2027 research papers; see [latex/issta/README.md](latex/issta/README.md) |

## Files

### Shared by all versions

| File | Content |
|---|---|
| `preamble.tex` | packages (booktabs, tabularx, amsmath, algorithm2e, listings, TikZ) and macros: datasets and versions (`\Dm`, `\Dp`, `\Pm`, `\Pp`), changed region `\dV`, semantics `\Paths`, `\Touch`, `\Ends`, sets (`\Ucal`, `\Acal`, `\Lcal`, `\Xcal`, `\Fcal`, `\Bcal`), names (`\tool`, `\combo`), confidence interval `\ci{lo}{hi}` |
| `refs.bib` | bibliography; the entries questioned by the review and every entry added after it were checked against their DOI or arXiv record |
| `fig/tikzsetup.tex` | TikZ styles and colours of all figures |
| `fig/fig_task.tex` | Figure 1: the task, from a CVE fix to a query that separates the two versions |
| `fig/fig_problem.tex` | Figure 2: one hypothesis evaluated on the vulnerable and the fixed version (motivating example) |
| `fig/fig_framework.tex` | Figure 3: the RGX framework (facts, exploitation, residuals, expansion, verification) |
| `fig/fig_tensor.tex` | Figure 4: the evidence tensor |
| `fig/fig_lattice.tex` | Figure 5: feasible band of the lattice and operation sets of a barrier site |
| `fig/fig_expansion.tex` | Figure 6: residual-guided expansion by call-graph radius and tier |

### Conference and arXiv versions

| File | Content |
|---|---|
| `paper.tex` | conference wrapper: `sigconf,review,anonymous`, anonymous author block, no appendix |
| `arxiv.tex` | arXiv wrapper: `sigconf,nonacm`, named authors, appendix |
| `authors.tex` | author block of the arXiv version: seven students and the corresponding author, Assoc. Prof. Dr. Huynh Quyet Thang and the e-mails of all authors |
| `abstract.tex` | abstract, following the template of the review, with the measured numbers |
| `body.tex` | body: introduction, motivating example, problem formulation, RGX, combination, evaluation (RQ1–RQ4 with p-values and Wilson intervals), threats to validity, related work, conclusion |
| `appendix.tex` | arXiv appendix: proofs of every result of the body, compared methods, research hypotheses, Python results, refusal reasons, budgets and roles, artifact |

### ISSTA 2027 version (`latex/issta/`)

| File | Content |
|---|---|
| `issta/issta.tex` | wrapper: `acmsmall,screen,review,anonymous`, PACMSE metadata, float settings for one column, references before the appendix |
| `issta/body.tex` | body adapted from `body.tex`: smaller figures and table fonts, proofs referenced to Appendix A, paragraph *Use of LLMs in the method* (required by the call), separate *Data Availability* section with an anonymous artifact link, introduction without *Results in brief* |
| `issta/abstract.tex` | abstract (same as `abstract.tex`) |
| `issta/appendix.tex` | Appendix A: proofs (closure, single pairs, trichotomy, minimal barriers, Theorem parts a–d) |
| `issta/README.md` | submission checklist for ISSTA 2027 and the plan for the additional experiments (Phương án 2) |

The three bodies are separate copies. A change of content (a number, a sentence) has to be made in `body.tex` and
in `issta/body.tex`.

## Where the numbers come from

The PRISMA counts of the essay (Section 2.2, `essay/Figure/fig_prisma.tex`) are produced by
`python -m qlscout.experiments.literature.screen` (`../code/qlscout/experiments/literature/`), which also writes the
figure.

Every number is computed by scripts from the released logs (`../code/qlscout/experiments/results/`): the tables by
`report.py`, `report_extras.py` and `g3_report.py`, and every p-value and interval by
`python -m qlscout.experiments.stats_report` (output `stats.json`). No number is entered by hand.
