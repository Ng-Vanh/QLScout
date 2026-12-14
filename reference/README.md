# Reference papers

PDFs of the works that QLScout is compared with or builds on directly, as the review asks (MoCQ, SemWeaver, CQLLM,
LLMDFA, MVP, Patch2QL, plus QLCoder, IRIS and KNighter), and the other works compared in Table 2.1 of the essay that have an
open-access copy (VulFix2Rule, TyPatch, QLPro, Irsan et al., DNA, LLift, FIRE, MOVERY, Getafix). The numbers quoted from QLCoder and IRIS in the paper and the
essay were checked against these copies. All files are publicly available from the publisher or arXiv; they are kept
here for checking, and their copyright stays with their authors and publishers.

| File | Work | Used for |
|---|---|---|
| `2511.08462v5.pdf` | Wang et al., *QLCoder: A Query Synthesizer for Static Analysis of Security Vulnerabilities*, ICLR 2026 | Main comparison. Published results: 53.4 % of 176 Java CVEs from 111 projects; about 10 % with Claude Code alone. The QLScout comparison uses its published per-CVE results (repository commit `b879ac2`), not a re-run. |
| `6217_IRIS_LLM_Assisted_Static_.pdf` | Li et al., *IRIS: LLM-Assisted Static Analysis for Detecting Security Vulnerabilities*, ICLR 2025 | CWE-Bench-Java benchmark; published IRIS and CodeQL results (55 vs 27 of 120 vulnerabilities with GPT-4). |
| `2025-SOSP-KNighter.pdf` | Yang et al., *KNighter: Transforming Static Analysis with LLM-Synthesized Checkers*, SOSP 2025 | Related work: LLM-synthesized checkers validated on patches. |
| `2401.12443v2.pdf` | Wang et al., *Patch2QL: Discover Cognate Defects in Open Source Software Supply Chain With Auto-generated Static Analysis Rules* | Related work: query generation from patches; basis of the patch-signature baseline. |
| `2504.16057v5-MoCQ.pdf` | Li et al., *Neuro-symbolic Static Analysis with LLM-generated Vulnerability Patterns* (MoCQ), arXiv 2504.16057 v5. Version 1 was titled *Automated static vulnerability detection via a holistic neuro-symbolic approach*, the title still used in `refs.bib`. | Related work and Table 2.1: an LLM learns vulnerability patterns with analyzer feedback. |
| `2610.34928-SemWeaver.pdf` | Yi et al., *Beyond Compilation Feedback: Refining Vulnerability Checkers with Program-Analysis Evidence* (SemWeaver), arXiv 2610.34928 | Related work and Table 2.1: checkers refined from patches with program-analysis evidence. |
| `applsci-16-00517-CQLLM.pdf` | Wang et al., *CQLLM: A Framework for Generating CodeQL Security Vulnerability Detection Code Based on Large Language Model*, Applied Sciences 16(1):517, 2026 (CC BY) | Related work and Table 2.1: CodeQL generation from vulnerability data. |
| `2402.10754-LLMDFA.pdf` | Wang et al., *LLMDFA: Analyzing Dataflow in Code with Large Language Models*, NeurIPS 2024 (arXiv 2402.10754) | Related work in the essay: dataflow analysis performed by an LLM instead of an analyzer. |
| `sec20-xiao-MVP.pdf` | Xiao et al., *MVP: Detecting Vulnerabilities using Patch-Enhanced Vulnerability Signatures*, USENIX Security 2020 (open access) | Related work and the patch-signature baseline (PatchSig follows MVP and Patch2QL). |
| `2612.12464-VulFix2Rule.pdf` | Feng et al., *A Fix Is a Specification: Synthesizing Vulnerability Detection Rules with Provable Alert Bounds* (VulFix2Rule), arXiv 2612.12464 | Table 2.1: the work closest to QLScout (rules from a fix checked on the two versions and on a corpus). |
| `2609.13728-TyPatch.pdf` | Wang et al., *TyPatch: Transforming Patches into Typestate Rules for Kernel Bug Detection*, arXiv 2609.13728 | Table 2.1: patches turned into typestate rules with a shared backend. |
| `2506.23644-QLPro.pdf` | Hu et al., *QLPro: Automated Code Vulnerability Discovery via LLM and Static Code Analysis Integration*, arXiv 2506.23644 | Table 2.1: an LLM labels APIs and writes CodeQL for a whole repository. |
| `2609.10412-Irsan-query-generation.pdf` | Irsan et al., *Towards Scalable and Cost-Efficient Vulnerability Detection: A Study on Automatic Query Generation*, arXiv 2609.10412 | Table 2.1: CodeQL generation from fix commits and CWEs. |
| `3803525.3804978-DNA.pdf` | Ale Ebrahim et al., *DNA: Automated Vulnerability Variant Detection through AI-Synthesized Queries*, EuroSec 2026 (CC BY) | Table 2.1: CodeQL variant queries from an advisory and its diff. |
| `2308.00245-LLift.pdf` | Li et al., *Enhancing Static Analysis for Practical Bug Detection: An LLM-Integrated Approach* (LLift), OOPSLA 2024; arXiv 2308.00245, whose title is *The Hitchhiker's Guide to Program Analysis: A Journey with Large Language Models* | Related work and Table 2.1: the analyzer keeps the decision and the LLM answers fixed questions. |
| `sec24-FIRE.pdf` | Feng et al., *FIRE: Combining Multi-Stage Filtering with Taint Analysis for Scalable Recurring Vulnerability Detection*, USENIX Security 2024 (open access) | Table 2.1: taint-path signatures from a flaw and its patch. |
| `sec22-MOVERY.pdf` | Woo et al., *MOVERY: A Precise Approach for Modified Vulnerable Code Clone Discovery from Modified Open-Source Software Components*, USENIX Security 2022 (open access) | Table 2.1 (with MVP): syntactic signatures from a flaw and its patch. |
| `1902.06111-Getafix.pdf` | Bader et al., *Getafix: Learning to Fix Bugs Automatically*, OOPSLA 2019 (arXiv 1902.06111) | Table 2.1: fix patterns learned from human fixes. |
| `580.pdf` | Lübbecke and Desrosiers, *Selected Topics in Column Generation*, Operations Research 2005 | Master / pricing decomposition that RGX follows (exploitation of a region, expansion by residuals). |
| `A_1013689704352.pdf` | Auer, Cesa-Bianchi and Fischer, *Finite-time Analysis of the Multiarmed Bandit Problem*, Machine Learning 2002 | UCB1 bound used by the scheduler of generator families. |

Merlin, Seldon and InspectJS from Table 2.1 have no open copy here. Every other cited work is listed with its venue or arXiv identifier in `../paper/latex/refs.bib`.
