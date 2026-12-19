# Theory: an average-case cost theory for threshold-driven document-at-a-time top-k retrieval

All statements below are proved here. Lemma 1 and Proposition 2 are also checked document by document by
`tests/test_engine.py` (1800/1800 counts match). Theorems 3–6 are checked numerically in E1/E2.
Numbering matches the manuscript.

## 1. Setting

* A query is fixed. A collection prefix of size N is processed document-at-a-time in docid order. Documents
  are D_1, …, D_N with scores S_i = s(D_i) ≥ 0. Non-matching documents have S_i = 0 and are never visited.
* **(A1) Exchangeable order.** (D_1, …, D_N) is exchangeable. This holds for an i.i.d. sample from a
  population μ, and also for the first N documents of a uniformly random permutation of a fixed corpus.
  Theorems 3 and 5 additionally use the i.i.d. form.
* **(A2) Threshold-driven rank-safe algorithm.** The algorithm keeps a min-heap of the best k scores among
  the documents it has fully scored. Its threshold θ is the heap minimum once the heap is full, and −∞
  before that. A scored document enters the heap iff its score exceeds θ. The work spent on document i is
  c(D_i, θ_{i−1}), where θ_{i−1} is the threshold when the traversal reaches D_i. The work function
  c : 𝒟 × [−∞, ∞) → [0, c̄] is non-increasing in θ. The algorithm is rank-safe: every document with
  s(D) > θ is fully scored. For **indicator costs**, c ∈ {0, 1} and c(D, θ) = 1 whenever s(D) > θ.
* **(A3) No ties.** The distribution of S restricted to (0, ∞) is continuous, and so is that of every
  bound sum UB(D) used below.

π(θ) := E c(D, θ) is the expected work per document at threshold θ. F̄(θ) := P(S > θ) is the score tail.
ψ(v) := π(F̄⁻¹(v)) is the work per document when the threshold sits at upper-tail mass v, with
F̄⁻¹(v) = inf{θ : F̄(θ) ≤ v}. Under (A2) ψ is non-decreasing in v. Under (A3) and indicator costs,
ψ(v) ≥ v.

## 2. Exact results

**Lemma 1 (threshold invariance).** Under (A2) and (A3), the threshold when any rank-safe algorithm
reaches document i is Θ_{i−1}: the k-th largest of S_1, …, S_{i−1} (−∞ if fewer than k of them are
positive). So the threshold path is the same for every safe algorithm, including exhaustive evaluation.

*Proof.* Induction on i. Assume the heap before document i holds the top-k (or all, if fewer than k) of
S_1..S_{i−1}, so the threshold is Θ_{i−1}. If S_i > Θ_{i−1}, safety forces D_i to be scored and it
enters the heap; the new heap is the top-k of S_1..S_i. If S_i ≤ Θ_{i−1} (strictly below by (A3)), D_i
may or may not be scored, but either way it does not enter, and Θ_i = Θ_{i−1} is again the k-th largest
of S_1..S_i. ∎

**Proposition 2 (work functions of three standard algorithms).** Let the query have ℓ terms with
index-wide bounds U_t. Write T(D) for the query terms in D and UB(D) = Σ_{t∈T(D)} U_t. Sort the terms
by U ascending, with prefix sums P_0 = 0 ≤ P_1 ≤ … ≤ P_ℓ. Let e(θ) = max{e : P_e ≤ θ} be the number of
non-essential lists, and E(θ) the remaining (essential) terms. Then, in document evaluations:

* EXH (exhaustive DAAT): c(D, θ) = 1[T(D) ≠ ∅].
* WAND: c(D, θ) = 1[UB(D) > θ]. Full evaluations happen exactly for these documents.
* MaxScore: c(D, θ) = 1[T(D) ∩ E(θ) ≠ ∅]. Documents are opened exactly for these.

All three are non-increasing in θ and rank-safe, so they are indicator costs under (A2). Pathwise, on
the same order, WAND-evaluated ⊆ MaxScore-opened ⊆ EXH-evaluated.

*Proof.* EXH is immediate. **WAND.** At each step WAND sorts the cursors by docid and finds the pivot:
the first cursor at which the cumulative bound exceeds θ. Any document d below the pivot docid has all
its lists among the cursors before the pivot, since those cursors are ≤ d and have not passed it. Hence
UB(d) ≤ (cumulative bound before the pivot) ≤ θ, so skipped documents have UB ≤ θ. The pivot document
is fully evaluated only if all preceding cursors sit on it; then it contains those terms, whose bound
sum exceeds θ. Otherwise one preceding cursor advances to the pivot docid, and no document ≥ pivot is
skipped. So a document is evaluated iff UB(D) > θ at the moment it is reached. **MaxScore.** A document
none of whose terms is essential has UB ≤ P_{e(θ)} ≤ θ, and MaxScore never opens it: candidate docids
are drawn only from essential cursors. Every document containing an essential term is reached by the
essential-list merge and opened. **Inclusion.** UB(D) > θ forces some term to be essential, since
otherwise UB(D) ≤ P_{e(θ)} ≤ θ. Lemma 1 gives the same θ on both paths. ∎

**Theorem 3 (exact expected work).** Under (A1, i.i.d. form), (A2) and (A3), with V_i ~ Beta(k, i−k):

E C(N, k) = Σ_{i=1}^{N} E π(Θ_{i−1}) = k·π(−∞) + Σ_{i=k+1}^{N} E ψ(V_i).

*Proof.* D_i is independent of Θ_{i−1}, which depends only on D_1..D_{i−1}, so
E c(D_i, Θ_{i−1}) = E π(Θ_{i−1}). For i ≤ k, Θ_{i−1} = −∞. For i > k, write S_j = F̄⁻¹(W_j) with W_j
i.i.d. U(0,1). This holds in distribution by the probability-integral transform; zero scores are mapped
consistently because F̄⁻¹ is monotone. Then Θ_{i−1} = F̄⁻¹(W_(k)), where W_(k) is the k-th smallest of
i−1 uniforms, and W_(k) ~ Beta(k, i−k). ∎

*Finite corpus.* For a random permutation of a fixed corpus of size N_pop, the threshold position has
the corresponding sampling-without-replacement law. The Beta form is its N_pop → ∞ limit; this is the
approximation used for the real-data predictions in E2.

**Theorem 4 (oracle–elasticity identity; exact).** Let C*(N, k) be the work of the same algorithm
started with θ₀ just below the final k-th score s_k(N) (θ₀ = −∞ if fewer than k documents match).
Under (A1), (A2) and (A3) with indicator costs:

E C*(N, k) = N · [E C(N, k) − E C(N−1, k)].

Equivalently, the expected speed-up from a perfect threshold estimate is the reciprocal of the
discrete collection-size elasticity:

E C(N,k) / E C*(N,k) = 1 / x_N, where x_N := N·Δ_N E C / E C(N, k).

*Proof.* Since Θ_{i−1} ≤ s_k(N) for all i, the oracle's threshold at document i is θ₀ throughout. By
exchangeability, E C* = N·E c(D_N, θ₀). Because C(N−1) is the work on the first N−1 documents,
E C(N) − E C(N−1) = E c(D_N, Θ_{N−1}). We show c(D_N, θ₀) = c(D_N, Θ_{N−1}) almost surely.

(i) S_N is not among the top k of S_1..S_N. Then the top k of all N equals the top k of the first N−1,
so s_k(N) = Θ_{N−1} and θ₀ is just below Θ_{N−1}. The work functions are indicators of
{UB(D) > θ}-type events (or constant), so by (A3) they take the same value at Θ_{N−1} and at θ₀,
except on a null set.

(ii) S_N is among the top k. Then S_N > Θ_{N−1} (no ties), so c(D_N, Θ_{N−1}) = 1 by safety. Also
S_N ≥ s_k(N) > θ₀, so c(D_N, θ₀) = 1.

If fewer than k documents match, both thresholds are −∞. ∎

*Remarks.* (a) The identity is exact for every N and k. It needs only exchangeability, not
independence, so it holds for a randomly permuted fixed corpus. (b) For general bounded costs (e.g.
postings scored), case (ii) can give different values. Since P(S_N in top k) = k/N, the error is at
most c̄·k in total. (c) Combined with Theorem 3 it gives the closed form
E C* = N·E ψ(W), W ~ Beta(k, N−k), used by `theory.expected_cost_oracle` (written there with
V ~ Beta(k, N−k+1) via E[g(V)/(1−V)] = (N/(N−k))·E g(W)).

## 3. Scaling laws

**Theorem 5 (homogeneity and complementary exponents).** Suppose ψ is bounded and non-decreasing (so
continuous almost everywhere). Let k → ∞ with N = rk, r ≥ 1 fixed. Then

E C(N, k) / k → G(r) := π(−∞) + ∫_{1/r}^{1} ψ(v) v^{−2} dv.

Hence (i) E C(λN, λk) / (λ·E C(N, k)) → 1 for every λ > 0, i.e. work is asymptotically positively
homogeneous of degree one in (N, k). (ii) At continuity points of ψ(1/r), the local exponents
x := ∂ ln C/∂ ln N and z := ∂ ln C/∂ ln k converge to x = rψ(1/r)/G(r) and z = 1 − x.
(iii) x = lim E C*/E C (Theorem 4).

*Proof.* V_i ~ Beta(k, i−k) has mean k/i and variance ≤ 1/(4i) ≤ 1/(4k), so V_i − k/i → 0 in
probability uniformly in i ∈ [k+1, rk]. Write (1/k) Σ_{i=k+1}^{rk} E ψ(V_i) = ∫_1^r h_k(t) dt with
h_k(t) = E ψ(V_{⌈kt⌉}). At every t where ψ is continuous at 1/t, h_k(t) → ψ(1/t). This holds for
almost every t, because a monotone function has countably many discontinuities. Bounded convergence
gives ∫_1^r ψ(1/t) dt = ∫_{1/r}^1 ψ(v) v^{−2} dv. (i) follows since G depends on (N, k) only through
r = N/k. For (ii), dG/dr = ψ(1/r) by the fundamental theorem of calculus. With C ≈ k·G(N/k),
x = r G'(r)/G(r), and Euler's relation for degree-one homogeneous functions gives x + z = 1.
(iii) follows from Theorem 4, since N·Δ_N E C / E C → rψ(1/r)/G(r). ∎

**Theorem 6 (power laws and the pruning exponent).** (a) *Universal lower bound.* For indicator costs,
ψ(v) ≥ v, so G(r) ≥ π(−∞) + ln r. This is the classical k(1 + ln(N/k)) top-k update count, and no
rank-safe threshold algorithm does less. (b) *Regular variation.* If ψ(v) ~ c·v^α·L(v) as v → 0, with
L slowly varying and 0 ≤ α < 1, then as r → ∞

G(r) ~ c·r^{1−α}·L(1/r) / (1−α),  x → 1−α,  z → α,  E C/E C* → 1/(1−α).

If α = 1 (an algorithm whose wasted work vanishes proportionally to the tail), G(r) ~ c·ln r and
x → 0.

*Proof.* (a) Integrate ψ(v) ≥ v against v^{−2}. (b) ∫_{1/r}^{1} v^{α−2} L(v) dv: the exponent is
α − 2 < −1, so by Karamata's theorem the integral is asymptotic to (1/r)^{α−1} L(1/r)/(1−α). The
constant π(−∞) is negligible. Apply Theorem 5 (ii) and (iii). ∎

*Interpretation.* α is a **pruning exponent**: the work per document falls like (tail mass)^α as the
threshold rises. The collection-size exponent is 1−α, and the depth exponent is α. Gallagher et al.
(2025) measured d-exponents of 0.6–0.98 for MaxScore/WAND/BMW, which correspond to α ≈ 0.02–0.4.

**Proposition 7 (staircase structure under term independence).** In the synthetic model, terms occur
independently with probability p_t, and impacts are U_t·u^γ. There ψ_WAND and ψ_MS are step functions
of the threshold. ψ_WAND jumps only at the subset sums of {U_t}, i.e. at most 2^ℓ − 1 values. ψ_MS
jumps only at the ℓ prefix sums P_e. So the local exponent x(N, k) is not constant: it oscillates as
s_k(N) crosses these values. A single power-law fit over a range of N averages over the plateaus.
If a bound sum lies close to s_k, the cost distribution is bimodal: with small probability the k-th
score stays below a step and the work jumps by a large factor. Sample means over few queries then
understate E C. E1 observes this, and E1b resolves it with more replicates.

*Proof.* Under the model, c(D, θ) depends on D only through T(D). The set of documents passing at θ
changes only when θ crosses a bound sum (WAND) or a prefix sum (MaxScore). ∎

## 4. Remarks

* **Fixed versus drifting index statistics.** The theory treats the work function as fixed. If each
  subset is indexed on its own (idf, avgdl and U_t recomputed on the subset, as in Gallagher et al.),
  π itself depends on N. Theorem 3 then applies with ψ_N, but the homogeneity of Theorem 5 is
  perturbed by the drift. E2 measures both settings.
* **Non-random docid orders.** (A1) fails under ordered or clustered docids. Lemma 1 and Proposition 2
  still hold pathwise, but Theorems 3–5 need not. E5 measures this.
* **Block-Max WAND.** BMW's decision for a document depends on the block maxima of its neighbours, so
  it is not a per-document work function, and Theorems 3–5 are not claimed for BMW. Its homogeneity is
  examined empirically only.
* **Connection to Fagin's Algorithm.** For m independently ordered sorted lists, FA's middleware cost
  N^{(m−1)/m}·k^{1/m} (Fagin, Lotem & Naor 2003, Sec. 3) is also positively homogeneous of degree one,
  with exponents summing to 1. Theorem 5 explains why this complementarity is not specific to FA: it
  follows from rank-based work under exchangeability. E0 reproduces the FA law and measures TA.
