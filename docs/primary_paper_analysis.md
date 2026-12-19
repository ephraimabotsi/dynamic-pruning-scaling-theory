# Primary paper analysis

## Selection

| Item | Value |
|---|---|
| Primary paper | R. Fagin, A. Lotem, M. Naor, "Optimal aggregation algorithms for middleware", *Journal of Computer and System Sciences* 66(4):614–656, 2003. DOI 10.1016/S0022-0000(03)00026-6 |
| Publisher | Elsevier (Academic Press) |
| Quartile | SCImago 2024: Q1 in Theoretical Computer Science (rank 14 in the category, SJR 1.033). Read from the SCImago category ranking page as indexed by web search on 2026-12-17. The SCImago journal page itself (id 12370) was unreachable from this environment (client error), so the full per-category history could not be read directly. |
| Open-access full text | arXiv cs/0204046 (author version, 41 pp.); also at the author's page (wisdom.weizmann.ac.il/~naor/PAPERS/middle_agg.pdf) |
| Target journal for this work | *Information Processing & Management* (Elsevier). SCImago: Q1 in all five categories in 2022, 2023, 2024 and 2025 (SJR 2025 = 1.845), verified on the SCImago journal page (id 12689) on 2026-12-17. |

### Why this paper, and what was tried first

The preferred anchor was a recent Q1 IEEE/Elsevier *journal* paper on dynamic pruning. Three
candidates in *Information Processing & Management* were checked for an open-access full text:

* Tolosa & Mallia (2023), algorithm selection for top-k retrieval. OpenAlex reports `is_oa: false`;
  no preprint was found.
* Daoud et al. (2016), two-tier top-k query processing. No open full text found.
* Turtle & Flood (1995), the original MaxScore paper. No open full text found.

These were not used as primary papers, because the brief requires open-access full texts. They are
cited from their bibliographic records only, for facts in their abstracts. The closest recent work
(Gallagher, Mackenzie & Moffat, SIGIR-AP 2025) is open access but is a conference paper, so it is
treated as the closest related work, not as the primary paper.

FLN 2003 is the canonical threshold-algorithm paper in databases and is open access. Its Section 3
recalls the only classical *probabilistic* cost law for threshold-style top-k aggregation:
FA's middleware cost O(N^{(m−1)/m} k^{1/m}) under independent list orderings. That makes it the natural
anchor for an average-case cost theory of threshold-driven top-k processing.

## Content (as read from the arXiv full text)

* **Model (Sec. 2).** N objects, m sorted lists of grades, monotone aggregation t. Middleware cost is
  s·c_S + r·c_R: sorted accesses s times their unit cost c_S, plus random accesses r times c_R.
* **FA (Sec. 3).** Sorted access proceeds in parallel until k objects have been seen in every list.
  Under probabilistically independent orderings its cost is O(N^{(m−1)/m} k^{1/m}) with arbitrarily
  high probability. This result is cited from Fagin's earlier work, not proved in FLN.
* **TA (Sec. 4).** Sorted access in parallel, random access for every object seen. The threshold is
  τ = t(x̄_1, …, x̄_m) over the last grades seen; TA halts once k objects have grade ≥ τ.
  Theorems 4.1 and 4.2 give correctness and bounded buffers.
* **Instance optimality (Secs. 5–6).** Theorem 6.1: TA is instance optimal among algorithms that make
  no wild guesses. Corollary 6.2 gives the optimality ratio m + m(m−1)c_R/c_S for strict t. These
  results are explicitly "without any underlying probabilistic model".
* **Probabilistic content.** Apart from the cited FA law, probability appears only in lower-bound
  arguments (Yao's principle, Theorems 9.3–9.4). TA receives no average-case analysis.
* **Open problems (Sec. 11).** Tightness of the optimality ratios, and other settings where instance
  optimality is meaningful. Information retrieval is listed as an application to explore. Inverted
  lists and document-at-a-time processing are not mentioned.

## Relation to dynamic pruning in IR

DAAT dynamic pruning (MaxScore, WAND, BMW) is the inverted-index descendant of threshold algorithms. It
keeps a running k-th best score θ and skips documents whose score upper bound cannot exceed θ. Unlike TA,
the lists are ordered by docid, not by grade, so FLN's sorted-access analysis does not apply. Its cost has
been studied empirically (Gallagher et al. 2025; Mallia et al. 2019; Tolosa & Mallia 2023), with
per-query prediction models (Wu & Fang 2014; Tonellotto & Macdonald 2020) and with a worst-case
algorithmic view. Gallagher et al. (2025) state that their scaling exponents are empirical fits with no
formal derivation.

## Exact reproduction targeted

The FA law in FLN Sec. 3 is a quantitative claim that can be reproduced exactly on CPU. E0 simulates FA
on m ∈ {2, 3, 4} independent lists with N up to 10^6 and k ∈ {1, 10, 100}. It fits the N- and
k-exponents and compares them with (m−1)/m and 1/m. TA's halting depth is measured on the same
instances; FLN gives no analytical prediction for it.
