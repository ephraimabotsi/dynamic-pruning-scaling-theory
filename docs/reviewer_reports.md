# Simulated peer review (internal; three adversarial reviewers) and actions taken

These are self-generated critiques written to stress-test the manuscript before submission. They are not real reviews.

## Reviewer 1 (IR efficiency specialist) — Major revision
1. *Counts are not latency.* Practitioners care about time; documents evaluated may not track time (MaxScore can score more postings yet be faster). **Action:** Limitations item (1) states that claims are about counts only; time fits are not used. **Residual:** a latency study on a large collection with PISA remains future work and is the main weakness for an IR audience.
2. *Small collections.* 0.13M/0.63M short documents vs MS MARCO/Gov2. **Action:** stated as limitation (2); the theory itself is size-free and the synthetic study reaches 10^7. **Residual:** reviewers may still require one large collection.
3. *Is BMW covered?* **Action:** explicitly excluded from theorems; empirical homogeneity (1.009) and oracle identity (corr 0.998) reported as observations.
4. *Gallagher comparison mixes time and counts.* **Action:** text compares only the ordering of exponents, not values.

## Reviewer 2 (applied probability) — Minor revision
1. *Theorem 4 proof relies on no ties; BM25 has ties.* **Action:** (A3) stated; tie effects quantified (≤0.2% in E5, ≈1% bias in E2 attributed partly to ties).
2. *Theorem 5 uses k→∞; real k=10.* **Action:** Theorem 3 and 4 are exact for finite k; finite-k excess of x+z is predicted (1.013–1.020) and observed (1.016–1.031).
3. *Novelty of Beta order statistics / k(1+ln(N/k)).* **Action:** credited as classical; novelty is located in Prop. 2, Thm 4 and the homogeneity explanation.
4. *Finite-population vs i.i.d. in E2.* **Action:** noted as the source of small negative bias; Thm 4 holds exactly under exchangeability.

## Reviewer 3 (methodology / reproducibility) — Minor revision
1. *Stage-one CI coverage 91.7% < 95%.* **Action:** pre-specified recheck rule, heavy-tail mechanism explained with a computed probability (2.2%) and confirmed by 10× replicates; two residual cells within numerical tolerance.
2. *Theory numerics.* **Action:** tolerance measured (0.3–0.5%) and reported.
3. *FA reproduction CI coverage 36/45.* **Action:** reported honestly; exponents match the exact law; residual consistent with the independence approximation of permutation positions.
4. *Primary paper is 2003 and from databases, not IR.* **Action:** justified in docs/primary_paper_analysis.md (no open-access Q1 IEEE/Elsevier IR journal paper on dynamic pruning could be obtained).

## Overall simulated decision: minor-to-major revision; most likely outcome at IP&M is "major revision" requesting a large-collection latency study.
