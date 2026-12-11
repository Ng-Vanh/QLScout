# Reference papers

PDFs of the works that QLScout is compared with or builds on directly, as the review asks (MoCQ, SemWeaver, CQLLM,
LLMDFA, MVP, Patch2QL, plus QLCoder, IRIS and KNighter). The numbers quoted from QLCoder and IRIS in the paper and the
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
| `580.pdf` | Lübbecke and Desrosiers, *Selected Topics in Column Generation*, Operations Research 2005 | Master / pricing decomposition that RGX follows (exploitation of a region, expansion by residuals). |
| `A_1013689704352.pdf` | Auer, Cesa-Bianchi and Fischer, *Finite-time Analysis of the Multiarmed Bandit Problem*, Machine Learning 2002 | UCB1 bound used by the scheduler of generator families. |

Every other cited work is listed with its venue or arXiv identifier in `../paper/latex/refs.bib`.
