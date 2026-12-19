# Research gap and adversarial novelty assessment

## Gap

No average-case theory explains how the cost of rank-safe, threshold-driven document-at-a-time
(DAAT) pruning grows with collection size N and retrieval depth k.

* Gallagher, Mackenzie & Moffat (SIGIR-AP 2025) fit T = c0 + c1·d^x·ℓ^y·k^z to 6.24M query executions
  over three collections, three scorers and four strategies. They report that dynamic pruning is
  sublinear in d and that the d- and k-exponents sum to about one. They give no formal derivation:
  the model is said to be loosely inspired by Wu & Fang (2014), and explanations are heuristic.
* Wu & Fang (CIKM 2014) and Tonellotto & Macdonald (TOIS 2020) predict per-query cost from term
  statistics and sampled synopses. They target per-query prediction, not scaling laws, and derive no
  exponents.
* Fagin, Lotem & Naor (JCSS 2003) analyse threshold algorithms for sorted-access middleware: instance
  optimality, without a probabilistic model. Their only probabilistic cost law is the cited FA bound
  N^{(m−1)/m} k^{1/m}. DAAT pruning over docid-ordered lists is not covered.
* Threshold estimation (Mallia et al. 2020; Gou et al. 2024; Petri et al. 2019) is evaluated
  empirically. No result links the maximum benefit of a perfect threshold to any other measurable
  property of the workload.

## Contribution claimed

1. **Exact expected-cost formula (Thm 3)** for any threshold-monotone rank-safe DAAT algorithm under
   random docid order. It is a Beta-mixture of the algorithm's work function ψ evaluated at the
   running threshold. It is exact for EXH, WAND (full evaluations) and MaxScore (documents opened),
   whose work functions are characterised in Prop. 2.
2. **Oracle–elasticity identity (Thm 4, exact, finite N and k):**
   E C*(N,k) = N·[E C(N,k) − E C(N−1,k)]. The speed-up from a perfect initial threshold equals the
   reciprocal of the local collection-size exponent. It holds under exchangeability alone, so it
   covers any corpus in random docid order.
3. **Degree-one homogeneity and complementary exponents (Thm 5).** x + z → 1, which gives the first
   explanation of the empirical regularity reported by Gallagher et al. The universal lower bound
   G(r) ≥ 1 + ln r and the pruning exponent α (Thm 6) turn measured exponents into a single
   interpretable parameter.
4. **Staircase structure (Prop. 7).** It explains why local exponents vary and why per-query cost
   distributions can be heavy-tailed when bound sums lie near the k-th score.
5. **Validation** on a synthetic model (420 cells, N up to 10^7), on two public corpora (AG News,
   DBpedia; 1.2M query executions; three index-statistics settings), on non-random docid orders, and
   by reproducing the FA law from the primary paper.

## Adversarial novelty search (log)

| # | Query (web search) | Closest hits | Pre-empts? |
|---|---|---|---|
| 1 | dynamic pruning MaxScore WAND theoretical analysis expected number of scored documents probabilistic model | Tonellotto/Macdonald efficiency work; Gallagher et al. 2025 (empirical); Hierarchical BM25 (arXiv 2608.00229) heuristic query-length argument | No |
| 2 | probabilistic analysis WAND MaxScore expected number of documents scored threshold order statistics random document order theory | Macdonald et al. upper-bound approximations (TOIS 2011, empirical); WAND patents; Broder et al. 2003 | No |
| 3 | Wu Fang analytical performance modeling top-k query processing | Wu & Fang CIKM 2014: per-query time prediction via term-pair intersections (Tonellotto & Macdonald 2020 describe the model, Eq. 1) | No: per-query predictor, no scaling law, no threshold dynamics |
| 4 | average-case analysis dynamic pruning query cost collection size sublinear theory k ln(N/k) heap updates | Upper-bound approximation and profiling papers (Mackenzie et al. SIGIR 2023); no theory | No |
| 5 | "dynamic pruning" theoretical model "collection size" exponent explanation query latency scaling 2025 2026 | Only Gallagher et al. 2025 (empirical); unrelated neural-network "dynamic pruning" | No |
| 6 | Fagin Lotem Naor optimal aggregation (full text read) | FA probabilistic law cited; TA instance-optimal; no average-case TA analysis; DAAT not mentioned | No |
| 7 | Tonellotto & Macdonald TOIS 2020 inverted-index synopsis (full text read) | Per-query synopsis sampling; Chernoff bounds for intersection sizes; no scaling law | No |
| 8 | Information Processing & Management dynamic pruning top-k 2021–2024 | Tolosa & Mallia 2023 (algorithm selection), Daoud et al. 2016 (two-tier) | No |

**Residual risk.** The k(1 + ln(N/k)) record count (Thm 6a) and the Beta law of order statistics are
classical and are credited as such. The novelty claim rests on: (i) applying them to safe DAAT pruning
through the work-function characterisation (Prop. 2); (ii) the oracle–elasticity identity (Thm 4);
(iii) the homogeneity explanation of x + z ≈ 1. No search surfaced these. A pre-submission check of
the ACM DL and DBLP for "threshold estimation" and "scaling" papers from 2026 is still recommended,
because the search tool covers only part of the literature.
