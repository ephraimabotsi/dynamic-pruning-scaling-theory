"""Analyse E6 (timing). Outputs results/E6_*.csv

1. Does time track the counted work?  Per-query OLS of median time on postings scored, seeks and
   documents evaluated (and block probes for BMW), per collection and algorithm; R^2 overall and for
   postings alone.
2. Time exponents: log-linear fit  ln T = a + x ln d + y ln ell + z ln k  on cell means of per-query
   median time, 95% CIs from a query bootstrap (B=300), next to the count exponents of E2 and the theory.
3. Gallagher-form nonlinear fit T = c0 + c1 d^x ell^y k^z on per-query times (comparability).
4. Oracle speed-up in time vs in documents evaluated, on the full collections.
"""
import os
import numpy as np, pandas as pd
from scipy.optimize import curve_fit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, "results", f)


def ols_r2(X, y):
    X = np.column_stack([np.ones(len(y))] + X)
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ b
    return b, 1 - res.var() / y.var()


def fit_loglinear(cm):
    X = np.column_stack([np.ones(len(cm)), np.log(cm.d), np.log(cm.ell), np.log(cm.k)])
    return np.linalg.lstsq(X, np.log(cm.val.values), rcond=None)[0]


def gal(X, c0, c1, x, y, z):
    d, ell, k = X
    return c0 + c1 * (d / 1e5) ** x * ell ** y * (k / 100) ** z


def main():
    D = pd.read_csv(R("E6_timing.tsv"), sep="\t")
    assert D.safe.min() == 1
    D = D[D.ell >= 2].copy()
    D["t_us"] = D.time_ns / 1e3
    # 1. time vs counts
    rows = []
    for (ds, alg), s in D.groupby(["dataset", "alg"]):
        feats = [s.postings.values.astype(float), s.seeks.values.astype(float), s.evals.values.astype(float)]
        if alg.startswith("BMW"):
            feats.append(s.bprobes.values.astype(float))
        _, r2 = ols_r2(feats, s.t_us.values)
        _, r2p = ols_r2([s.postings.values.astype(float)], s.t_us.values)
        _, r2e = ols_r2([s.evals.values.astype(float)], s.t_us.values)
        rows.append(dict(dataset=ds, alg=alg, n=len(s), r2_all_counts=r2, r2_postings=r2p, r2_evals=r2e,
                         mean_time_us_full=s[s.d == s.d.max()].t_us.mean()))
    C = pd.DataFrame(rows); C.to_csv(R("E6_time_vs_counts.csv"), index=False)
    print("1. per-query R^2 of median time on counted work:")
    print(C.round(3).to_string(index=False))

    # 2. time exponents with bootstrap, vs count exponents (E2) and theory
    rng = np.random.default_rng(5)
    E2 = pd.read_csv(R("E2_exponents.csv")); E2 = E2[(E2.tag == "real2")]
    TH = pd.read_csv(R("E2_exponents_theory.csv"))
    rows = []
    for (ds, alg), s in D.groupby(["dataset", "alg"]):
        cm = s.groupby(["ell", "k", "d"]).t_us.mean().rename("val").reset_index()
        b = fit_loglinear(cm)
        piv = s.pivot_table(index=["ell", "qid"], columns=["k", "d"], values="t_us")
        qids = {e: piv.loc[e].index.values for e in sorted(s.ell.unique())}
        bs = []
        for _ in range(300):
            parts = [piv.loc[e].loc[rng.choice(qids[e], len(qids[e]))].mean() for e in qids]
            cmb = pd.concat(parts, keys=list(qids), names=["ell"]).rename("val").reset_index()
            bs.append(fit_loglinear(cmb)[[1, 3]])
        bs = np.array(bs); lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
        ce = E2[(E2.dataset == ds) & (E2.alg == alg)]
        ev = ce[ce.metric == "evals"].iloc[0]; po = ce[ce.metric == "postings"].iloc[0]
        th = TH[(TH.dataset == ds) & (TH.alg == alg)]
        cmp_ = s.groupby(["ell", "k", "d"]).considered.mean().rename("val").reset_index()
        x_piv = fit_loglinear(cmp_[cmp_.val > 0])[1] if alg.startswith(("WAND", "BMW")) else np.nan
        rows.append(dict(dataset=ds, alg=alg, x_time=b[1], x_time_lo=lo[0], x_time_hi=hi[0], z_time=b[3], z_time_lo=lo[1], z_time_hi=hi[1],
                         x_evals=ev.x, z_evals=ev.z, x_postings=po.x, z_postings=po.z,
                         x_pivots=x_piv, x_theory=th.x_theory.iloc[0] if len(th) else np.nan, z_theory=th.z_theory.iloc[0] if len(th) else np.nan))
    X = pd.DataFrame(rows); X.to_csv(R("E6_time_exponents.csv"), index=False)
    print("\n2. exponents: time vs counts vs theory")
    print(X[["dataset", "alg", "x_time", "x_time_lo", "x_time_hi", "x_postings", "x_evals", "x_theory", "z_time", "z_postings", "z_evals", "z_theory"]].round(3).to_string(index=False))

    # 3. Gallagher nonlinear form on per-query times
    rows = []
    for (ds, alg), s in D.groupby(["dataset", "alg"]):
        Xv = (s.d.values.astype(float), s.ell.values.astype(float), s.k.values.astype(float))
        try:
            p, _ = curve_fit(gal, Xv, s.t_us.values, p0=[5, 50, 0.8, 0.5, 0.2],
                             bounds=([0, 0, -1, -1, -1], [np.inf, np.inf, 3, 3, 3]), method="trf", maxfev=20000)
            rows.append(dict(dataset=ds, alg=alg, c0_us=p[0], c1_us=p[1], x=p[2], y=p[3], z=p[4]))
        except RuntimeError as e:
            rows.append(dict(dataset=ds, alg=alg, error=str(e)))
    G = pd.DataFrame(rows); G.to_csv(R("E6_gallagher_fit.csv"), index=False)
    print("\n3. Gallagher-form fit on per-query median times (microseconds):")
    print(G.round(3).to_string(index=False))

    # 4. oracle speed-up: time vs counts, full collections
    rows = []
    for ds, s in D[D.d == D.groupby("dataset").d.transform("max")].groupby("dataset"):
        m = s.groupby(["alg", "ell", "k"])[["t_us", "evals"]].mean()
        for a in ("MS", "WAND", "BMW"):
            for (ell, k) in m.loc[a].index:
                rows.append(dict(dataset=ds, alg=a, ell=ell, k=k,
                                 speedup_time=m.loc[(a, ell, k), "t_us"] / m.loc[(a + "+O", ell, k), "t_us"],
                                 speedup_evals=m.loc[(a, ell, k), "evals"] / m.loc[(a + "+O", ell, k), "evals"]))
    O = pd.DataFrame(rows); O.to_csv(R("E6_oracle_time.csv"), index=False)
    print("\n4. oracle speed-up, time vs documents evaluated (full collections):")
    print(O.groupby(["dataset", "alg"])[["speedup_time", "speedup_evals"]].agg(["mean", "max"]).round(2).to_string())
    print("corr(speedup_time, speedup_evals) =", round(np.corrcoef(O.speedup_time, O.speedup_evals)[0, 1], 3))


if __name__ == "__main__":
    main()
