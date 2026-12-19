"""E0: reproduction of the probabilistic FA cost law in the primary paper
(Fagin, Lotem & Naor, JCSS 2003, Sec. 3: middleware cost O(N^{(m-1)/m} k^{1/m}) for m independent
lists), plus TA's halting depth (sum aggregate) on the same instances.
Fits log(mean depth) = a + x log N + z log k per m, with 95% CIs from a replicate bootstrap.
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "src", "fa_sim")
NS = [10_000, 31_623, 100_000, 316_228, 1_000_000]
MS = [2, 3, 4]
KS = [1, 10, 100]


def job(a):
    N, m, k, quick = a
    reps = (200 if N <= 100_000 else 50) if not quick else 3
    out = subprocess.run([SIM, str(N), str(m), str(k), str(reps), str((1_000_003 * N + 1009 * m + k) % (1 << 61))], check=True,
                         capture_output=True, text=True).stdout
    return out


def main(quick=False):
    raw = os.path.join(ROOT, "results", "E0_fa.csv")
    if os.path.exists(raw) and not quick:
        D = pd.read_csv(raw)
    else:
        jobs = [(N, m, k, quick) for N in NS for m in MS for k in KS]
        with ThreadPoolExecutor(2) as ex:
            outs = list(ex.map(job, jobs))
        rows = [l.split("\t") for o in outs for l in o.strip().split("\n")]
        D = pd.DataFrame(rows, columns=["N", "m", "k", "rep", "FA", "TA"]).astype(int)
        D.to_csv(raw, index=False)
    rng = np.random.default_rng(3)
    res = []
    for m, s in D.groupby("m"):
        for alg in ("FA", "TA"):
            def fit(df):
                c = df.groupby(["N", "k"])[alg].mean().reset_index()
                X = np.column_stack([np.ones(len(c)), np.log(c.N), np.log(c.k)])
                return np.linalg.lstsq(X, np.log(c[alg].values), rcond=None)[0]
            b = fit(s)
            bs = []
            for _ in range(500):
                idx = np.concatenate([rng.choice(ix, len(ix)) for ix in s.groupby(["N", "k"]).indices.values()])
                bs.append(fit(s.iloc[idx]))
            bs = np.array(bs)
            lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
            sl, sh = np.percentile(bs[:, 1] + bs[:, 2], [2.5, 97.5])
            res.append(dict(m=m, alg=alg, x=b[1], x_lo=lo[1], x_hi=hi[1], z=b[2], z_lo=lo[2], z_hi=hi[2],
                            x_plus_z=b[1] + b[2], xz_lo=sl, xz_hi=sh,
                            x_claim=(m - 1) / m if alg == "FA" else np.nan, z_claim=1 / m if alg == "FA" else np.nan))
    R = pd.DataFrame(res)
    # exact finite-k law: an object is seen in all m lists after depth max of its m positions; the
    # FA depth is the k-th smallest of N such maxima, so (T/N)^m ~ Beta(k, N-k+1) and
    # E T = N Gamma(k+1/m) Gamma(N+1) / (Gamma(k) Gamma(N+1+1/m))  ~  N^{(m-1)/m} Gamma(k+1/m)/Gamma(k).
    from scipy.special import gammaln
    cell = D.groupby(["N", "m", "k"]).FA.agg(["mean", "std", "count"]).reset_index()
    cell["pred"] = cell.N * np.exp(gammaln(cell.k + 1 / cell.m) - gammaln(cell.k) + gammaln(cell.N + 1) - gammaln(cell.N + 1 + 1 / cell.m))
    cell["rel_err"] = (cell["mean"] - cell.pred) / cell.pred
    cell["inside95"] = (cell["mean"] - cell.pred).abs() <= 1.96 * cell["std"] / np.sqrt(cell["count"])
    cell.to_csv(os.path.join(ROOT, "results", "E0_fa_cells.csv"), index=False)
    print(f"FA exact finite-k law: {cell.inside95.sum()}/{len(cell)} cells inside 95% CI; "
          f"max |rel err| {100 * cell.rel_err.abs().max():.2f}%")
    for m in MS:
        c = cell[cell.m == m]
        X = np.column_stack([np.ones(len(c)), np.log(c.N), np.log(c.k)])
        b = np.linalg.lstsq(X, np.log(c.pred.values), rcond=None)[0]
        R.loc[(R.m == m) & (R.alg == "FA"), "x_exactlaw"] = b[1]
        R.loc[(R.m == m) & (R.alg == "FA"), "z_exactlaw"] = b[2]
    R.to_csv(os.path.join(ROOT, "results", "E0_fa_exponents.csv"), index=False)
    print(R.round(3).to_string())


if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
