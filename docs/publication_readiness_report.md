# Publication readiness report — Project 2 (DB/IR)

**Target:** Information Processing & Management (Elsevier; SCImago Q1 in all categories 2022–2025, verified).
**Primary paper:** Fagin, Lotem & Naor, JCSS 2003 (Elsevier; SCImago 2024 Q1, Theoretical Computer Science).

| Criterion | Status | Score |
|---|---|---|
| Genuine gap with adversarial novelty search | Gap confirmed (no average-case theory of DAAT pruning; Gallagher et al. 2025 state exponents are empirical). 8 searches logged. | 9/10 |
| Theory correctness | Lemma 1, Prop. 2, Thms 3–6, Prop. 7 proved; Prop. 2 verified 1800/1800; Thm 4 verified pathwise and by Monte Carlo | 9/10 |
| Experimental validation | 420 synthetic cells; 1.21M real query executions, 2 collections, 3 stats settings; docid orders; FA reproduction | 8/10 |
| Statistical rigour | 95% CIs, query bootstrap, pre-specified recheck rule, numerical tolerance quantified | 9/10 |
| External validity | small short-document collections; counts not time; BM25 only; BMW empirical only | 6/10 |
| Reproducibility | one-command run (quick ≈5 min / full ≈1.5 h CPU), SHA-256 of data, audit script | 10/10 |
| Manuscript | 12 pp. (article layout), ~6,200 words, 7 figures, 5 tables, 22 verified references, numbers audited | 9/10 |

**Overall: 87/100.** Not a guarantee of acceptance.

## Must be done by the authors before submission
1. Check every proof (docs/theory.md, manuscript §§3–4) independently.
2. Add author names, affiliations, CRediT statement, funding, competing-interest and generative-AI declarations.
3. Compile with `elsarticle` (e.g. Overleaf); the file switches automatically. Prepare highlights (manuscript/highlights.txt).
4. Re-run the novelty check in ACM DL / DBLP for 2026 work on dynamic-pruning cost theory.

## Timing study added (19 Dec 2026)
E6 measured wall time (7 repeats per query, single core). Time tracks counted work (R² 0.82–0.94) but scales faster than evaluations (size exponents 0.87–0.98; x+z 1.19–1.35), because pivot selection and cursor seeks are not in the model. The manuscript's claims were narrowed accordingly: the theory explains evaluation work, not latency, and the practical advice on threshold estimation now distinguishes time from evaluations.

## Strongly recommended (most likely reviewer request)
* Add one large collection (e.g. MS MARCO passages via PISA) with wall-clock latency, to test whether time exponents follow the count theory.
