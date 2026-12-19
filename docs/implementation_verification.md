# Implementation verification

| Check | Method | Result |
|---|---|---|
| Rank safety | every pruned run compared with exhaustive top-k scores (tolerance 1e-9 rel.) | 33,432 synthetic + 1,209,600 E2 + 201,600 E5 rows: all safe |
| Prop. 2 work functions (exact) | `tests/test_engine.py`: independent Python BM25 + threshold path + per-document predicted counts for EXH, WAND, MS and oracle variants; random indexes, subsets d<N, k in {1,3,5,10,50} | 1800/1800 counts identical |
| Thm 3 (Beta formula) | `tests/test_theory.py` T3: direct heap simulation, 400 replicates | theory 432.7 vs sim 434.2 ± 4.6 |
| Thm 4 (oracle identity, fixed corpus, random permutations) | T4 + pathwise per-document check T5 on all 3000 documents | E C* = 147 vs 146.5 ± 16.4; pathwise equality holds for every document |
| Thm 6(a) floor k(1+H_N−H_k) | T6 | 129.5 ± 1.0 vs 129.9 |
| Theory numerics | varying i-nodes (300→2000) and stratified sample size (2e5→1e6) | numerical tolerance ≈0.3–0.5% at k=1000; E1 analysis uses 2000 nodes |
| Engine vs independent simulation | ad-hoc direct Python simulation (not shipped) of WAND (SA, N=2e5, k=10, 60 reps) during development | 2005 ± 51 vs engine 2013 ± 26 |
| FA simulator | exact finite-k law E T = NΓ(k+1/m)Γ(N+1)/(Γ(k)Γ(N+1+1/m)) | 36/45 cells inside 95% CI; max mean rel. err per (m,k) 1.55%; no systematic sign |
| Manuscript numbers | `src/audit_numbers.py` recomputes 50+ quoted values from results/ | 0 failing claims |

## Bugs found and fixed during the project (all before final results)
1. Theory evaluation with plain Monte-Carlo populations under-resolved the extreme score tail where the WAND pass function jumps (errors up to 30% for oracle runs); replaced by stratification over presence patterns with exact pattern probabilities. Engine was confirmed correct by an independent simulation before the change.
2. Oracle formula ignored the event "fewer than k documents match" (no threshold exists): fixed exactly via the Binomial count.
3. Real-data engine took term bounds U_t from the subset even with full-collection statistics; added statistics mode 2 (fixed bounds = setting of the theory); the old mode is kept as an ablation (`real0`).
4. E0 seed formula `N mod 1000` gave identical random streams for N = 1e4, 1e5, 1e6; replaced by independent per-cell seeds and replicates raised to 200/50; E0 re-run in full.
5. Pandas 3 `groupby.apply` dropped grouping columns in the E0 bootstrap; replaced by index resampling.
6. LaTeX: `\\ [Affiliation]` parsed as a length; fixed.

## Not verified / out of scope
* BMW has no per-document work function; it is validated empirically only.
* Wall-clock times are recorded but not used for claims (tens–hundreds of µs per query; overhead-dominated).
* Implementations are re-implementations, not PISA; no comparison against PISA binaries was possible (not built in this environment).
