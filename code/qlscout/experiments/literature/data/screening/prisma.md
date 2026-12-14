# PRISMA 2020 flow counts (2026-12-14)

Search run: 2026-12-01 to 2026-12-13, period 2015-01-01 to 2026-12-13. Screening model: deepseek-v4-flash.

## Identification

- Records identified from databases: **7208**
  - OpenAlex: 5967
  - arXiv: 1241
- Duplicate records removed: **831**
- Records marked ineligible by automation tools: **2843**
  - not a research record (OpenAlex type: dataset, software, editorial, erratum, ...): 495
  - OpenAlex field outside computing (not Computer Science, Engineering, Mathematics, Decision Sciences): 1155
  - no security or program-analysis term in title and abstract: 216
  - no open-access full text (OpenAlex open_access.is_oa is false and the work is not on arXiv): 977

## Screening (title and abstract)

- Records screened: **3534** (LLM decisions: {'include': 105, 'exclude': 3364, 'unsure': 65})
- Records excluded: **3431**; passed to full text: **103**; pending: 0
- Human check: 3 records checked, 2 LLM decisions overridden
- Agreement LLM vs human (include/exclude, Cohen's kappa): 0.0 on 3 records
- Random sample of LLM exclusions: 0 checked, 0 relevant (estimated missed works: None)

## Full text

- Reports sought: **103**; not retrieved: **1**; assessed: **102**; pending: 0
- Reports excluded: **60**
  - E1 does not synthesize or infer an analysis: 55
  - another report of an included study (MoCQ, arXiv:2504.16057): 1
  - E1 rules written by hand, not synthesized: 1
  - E2 no evaluation on real programs: 2
  - E1 identifies affected versions, no detector: 1

## Other methods (citation searching)

- Records: **6** (plus 0 already found by the database search)
- Reports sought 6, not retrieved 0, assessed 6, excluded 0, included 6

## Included

- Studies included in review: **48**

## Automation rules

- A1_type: not a research record (OpenAlex type: dataset, software, editorial, erratum, ...)
- A2_field: OpenAlex field outside computing (not Computer Science, Engineering, Mathematics, Decision Sciences)
- A3_year: published before 2015
- A4_topic: no security or program-analysis term in title and abstract
- A5_closed: no open-access full text (OpenAlex open_access.is_oa is false and the work is not on arXiv)

## Screening criteria given to the LLM

```
Inclusion (both must hold):
  I1. The work synthesizes or infers static-analysis queries (e.g. CodeQL, Semgrep, Datalog), checkers or taint
      specifications (sources, sinks, sanitizers), or derives vulnerability detectors from patches (signatures,
      variant analysis, recurring vulnerabilities).
  I2. It is evaluated on real vulnerabilities or real programs.
Exclusion:
  E1. It does not produce an analysis of the kind in I1: e.g. it only classifies code as vulnerable (ML/LLM
      detection, prediction), only repairs code, only runs existing tools, is a survey, or is off topic.
  E2. It has no evaluation on real vulnerabilities or real programs (position paper, idea, toy examples only).
```
