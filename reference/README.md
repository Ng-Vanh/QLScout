# Reference papers

PDFs of the works that QLScout is compared with or builds on directly. The numbers quoted from them in the paper
and the essay were checked against these copies.

| File | Work | Used for |
|---|---|---|
| `2511.08462v5.pdf` | Wang et al., *QLCoder: A Query Synthesizer for Static Analysis of Security Vulnerabilities*, ICLR 2026 | Main comparison. Published results: 53.4 % of 176 Java CVEs from 111 projects; about 10 % with Claude Code alone. The QLScout comparison uses its published per-CVE results (repository commit `b879ac2`), not a re-run. |
| `6217_IRIS_LLM_Assisted_Static_.pdf` | Li et al., *IRIS: LLM-Assisted Static Analysis for Detecting Security Vulnerabilities*, ICLR 2025 | CWE-Bench-Java benchmark; published IRIS and CodeQL results (55 vs 27 of 120 vulnerabilities with GPT-4). |
| `2025-SOSP-KNighter.pdf` | Yang et al., *KNighter: Transforming Static Analysis with LLM-Synthesized Checkers*, SOSP 2025 | Related work: LLM-synthesized checkers validated on patches. |
| `2401.12443v2.pdf` | Wang et al., *Patch2QL: Discover Cognate Defects in Open Source Software Supply Chain With Auto-generated Static Analysis Rules* | Related work: query generation from patches; basis of the patch-signature baseline. |
| `580.pdf` | Lübbecke and Desrosiers, *Selected Topics in Column Generation*, Operations Research 2005 | Master / pricing decomposition that RGX follows (exploitation of a region, expansion by residuals). |
| `A_1013689704352.pdf` | Auer, Cesa-Bianchi and Fischer, *Finite-time Analysis of the Multiarmed Bandit Problem*, Machine Learning 2002 | UCB1 bound used by the scheduler of generator families. |

Every other cited work is listed with its venue or arXiv identifier in `../paper/latex/refs.bib`.
