# The price of a running threshold — reproducibility package (Project 2, DB/IR)

Exact average-case theory and scaling laws for safe dynamic pruning (MaxScore, WAND; BMW empirical),
validated on a synthetic model and on AG News / DBpedia with BM25, plus a reproduction of the
Fagin's Algorithm cost law from the primary paper (Fagin, Lotem & Naor, JCSS 2003).

## Quick start
```
pip install -r requirements.txt          # numpy, scipy, pandas, matplotlib; needs gcc, pdflatex
python3 run_all.py --quick               # ~5 min: compile, tests, smoke runs, tables/figures/audit from shipped results
python3 run_all.py                       # ~1.5 h on 2 cores: download data, rebuild indexes, rerun everything
```
CPU only; no GPU. Data are downloaded from public GitHub mirrors (SHA-256 recorded in
`data/dataset_information.json` after download). Raw/processed data are not shipped.

## Layout
| Path | Content |
|---|---|
| `src/engine.c` | DAAT engines (EXH, MaxScore, WAND, BMW, oracle-threshold variants) with work counters and safety checks; real (BM25) and synthetic modes |
| `src/fa_sim.c` | Fagin's Algorithm and TA simulator (E0) |
| `src/theory.py` | Theorem 3 (exact expected work), Theorem 4 (oracle), elasticities, model populations |
| `src/build_index.py`, `make_queries.py`, `download_data.py` | data pipeline |
| `src/exp_*.py`, `analyze_*.py` | experiments E0, E1, E1b, E2, E5 and their analyses |
| `src/make_figures.py`, `make_tables.py`, `audit_numbers.py` | figures, LaTeX tables + `results/numbers.json`, manuscript number audit |
| `tests/` | `test_engine.py` (safety + exact work characterisation, 1800 checks), `test_theory.py` (Monte Carlo checks of Thms 3, 4, 6a) |
| `docs/` | theory with proofs, primary-paper analysis, gap & novelty log, literature register, verification, simulated reviews, readiness report |
| `results/` | all summary CSVs and raw engine outputs used in the paper |
| `manuscript/` | LaTeX (auto-switches to `elsarticle` when installed), PDF, DOCX, tables, figures, highlights, cover letter draft, checklist |

## Key results
* Prop. 2 work functions: 1800/1800 exact matches; all 1.44M engine runs (pruned results checked against exhaustive) rank-safe.
* E1: median |error| 0.13% over 420 cells; 418/420 consistent after the pre-specified recheck.
* E2: median |error| 0.05–1.0% per algorithm; fitted exponents within 0.013 of theory; oracle identity corr 0.997.
* E0: FA size exponents 0.502/0.666/0.744 vs (m−1)/m; depth exponents match the exact finite-k law.
* E6 (timing): wall time scales faster than evaluation work (size exponents 0.87–0.98) because pivot selection and cursor seeks dominate; the theory predicts work, not latency.

See `docs/publication_readiness_report.md` for limitations and author to-dos.


---

## Replication guide

**Paper:** The price of a running threshold: exact average-case theory and scaling laws for safe dynamic pruning
**Target journal:** Information Processing & Management (target; not yet submitted)
**Primary paper extended:** R. Fagin, A. Lotem, M. Naor, Optimal aggregation algorithms for middleware, JCSS 66(4), 2003

### 1. Set up
```bash
git clone <this repository> && cd <this repository>
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# also needed: gcc, and pdflatex (TeX Live) to rebuild the manuscript PDF
```

### 2. Fast check (~1-2 min)
```bash
python3 run_all.py --quick
```
Compiles the C code, runs all tests, and regenerates analyses, tables, figures and the manuscript PDF from the
results stored in `results/`. Use this to confirm the repository is intact.

### 3. Full replication (~1.5 h on 2 cores)
```bash
python3 run_all.py
```
Re-downloads any data, reruns every experiment from scratch (run the timing study, E6, on an otherwise idle machine), and regenerates every result, table, figure and
the PDF. Compare the regenerated `results/` with the committed versions (`git diff --stat results/`).

### 4. Data
AG News and DBpedia (Zhang, Zhao & LeCun 2015 benchmarks) are downloaded from public GitHub mirrors by `src/download_data.py`; SHA-256 digests are written to `data/dataset_information.json`. Small per-collection metadata and the exact query sets used in the paper are kept in `data/processed/*/meta.json` and `queries.txt`. `results/E2_real.tsv` is stored gzip-compressed and unpacked automatically by `run_all.py`.

### 5. Headline results to confirm
| Result | Paper value | Where to check |
|---|---|---|
| Engine work counts vs exact characterisation | 1800 of 1800 match | `tests/test_engine.py` |
| Synthetic theory vs simulation (420 cells) | median error 0.13%; 418/420 consistent after recheck | `results/E1_theory_vs_sim.csv`, `E1b_recheck.csv` |
| Real collections, theory vs measured | median error 0.05 to 1.0% per algorithm | `results/E2_theory_vs_meas.csv` |
| Fitted exponents vs theory | within 0.013 | `results/E2_exponents*.csv` |
| Oracle-elasticity identity on real data | correlation 0.997, mean gap 0.011 | `results/E2_oracle_identity.csv` |
| FA size exponents (m = 2, 3, 4) | 0.502, 0.666, 0.744 | `results/E0_fa_exponents.csv` |
| Non-random docid order, WAND, DBpedia, k = 10 | +33% work | `results/E5_order_summary.csv` |
| Wall-time size exponents (timing study, 7 repeats per query) | 0.87 to 0.98 (larger than work exponents) | `results/E6_time_exponents.csv` |
| Perfect-threshold speed-up in time, MaxScore / WAND | 1.67-1.79x / 1.44-1.60x on average | `results/E6_oracle_time.csv` |

### 6. Built-in checks
`tests/test_engine.py` (rank safety + exact work characterisation), `tests/test_theory.py` (Monte Carlo checks of Theorems 3, 4 and 6a), `src/audit_numbers.py` (every manuscript number, from `results/numbers.json`).

### Environment used for the paper
Linux, 2 CPU cores (Intel Xeon 2.1 GHz), ~7 GB RAM, no GPU. Python 3.13.18, numpy 2.5.3, scipy 1.18.1,
pandas 3.0.5, matplotlib 3.11.2, gcc 13.3.0 (`-O3 -march=native`), pdfTeX (TeX Live 2023), pandoc 3.1.3.
Exact versions: `docs/environment_versions.txt`. Newer versions should work; if a number differs, install
these versions first (`pip install numpy==2.5.3 scipy==1.18.1 pandas==3.0.5 matplotlib==3.11.2`).

### Determinism
Every simulation is seeded (seeds are written next to the results), and the C code uses its own
xorshift/xoshiro generators, so counts and statistics reproduce exactly on the same compiler and libraries.
Two things can differ slightly on another machine: wall-clock timings (never used for claims), and the last
digit of numerically integrated quantities if numpy/scipy versions change. `src/audit_numbers.py` will report
any manuscript number that no longer matches the regenerated results.

### 7. Where things are
* `manuscript/` — LaTeX source, compiled PDF and DOCX, cover-letter draft, submission checklist.
* `docs/theory.md` — all theorems and proofs; `docs/implementation_verification.md` — what was verified and how.
* `docs/publication_readiness_report.md`, `docs/reviewer_reports.md` — internal readiness score and simulated
  reviews (not real reviews).

### 8. Before submission (author tasks)
Check every proof; add author names, affiliations and declarations; compile with the journal's official class
(the LaTeX switches automatically on Overleaf); re-run the novelty search; archive this repository with a DOI
(e.g. Zenodo) and cite it in the data-availability statement.
