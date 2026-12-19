"""Analyse E2 (real collections, nested random subsets) and E5 (docid order).

1. Per-query theory predictions (Thm 3, Cor 5) from the *full* collection used as the population,
   for every subset size d and k; compared with engine counts in the fixed-statistics setting (real2).
2. Gallagher-style exponent fits  log C = a + x log d + y log ell + z log k  per algorithm and
   statistics setting, with 95% CIs from a query bootstrap (B=300).  Also the nonlinear wall-time
   model T = c0 + c1 d^x ell^y k^z of Gallagher et al. (2025, Eq. 1) on per-query times.
3. Oracle identity: C*/C (measured) vs the local d-elasticity (measured and theory).
Outputs: results/E2_*.csv, results/E5_*.csv
"""
import json, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy.optimize import curve_fit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import theory
from exp_real import SUBSETS, KS

K1, BB = 0.9, 0.4
_IDX = {}


def load(ds):
    if ds not in _IDX:
        p = os.path.join(ROOT, "data", "processed", ds, "index.bin")
        with open(p, "rb") as f:
            N, V, P = np.fromfile(f, np.int64, 3)
            dl = np.fromfile(f, np.int32, N); offs = np.fromfile(f, np.int64, V + 1)
            pdoc = np.fromfile(f, np.int32, P); ptf = np.fromfile(f, np.int32, P)
        _IDX[ds] = (int(N), dl, offs, pdoc, ptf)
    return _IDX[ds]


def query_population(ds, terms):
    N, dl, offs, pdoc, ptf = load(ds)
    avgdl = dl.mean()
    docs, imps, U = [], [], []
    for t in terms:
        s, e = offs[t], offs[t + 1]
        d = pdoc[s:e]; tf = ptf[s:e].astype(float)
        idf = np.log(1 + (N - (e - s) + 0.5) / ((e - s) + 0.5))
        w = idf * tf * (K1 + 1) / (tf + K1 * (1 - BB + BB * dl[d] / avgdl))
        docs.append(d); imps.append(w); U.append(w.max())
    alld = np.unique(np.concatenate(docs))
    n = len(terms); M = len(alld)
    S = np.zeros(M); mem = np.zeros((M, n), bool)
    for j in range(n):
        pos = np.searchsorted(alld, docs[j]); S[pos] += imps[j]; mem[pos, j] = True
    U = np.array(U)
    ub = mem @ U
    order = np.argsort(U, kind="stable")
    P = np.concatenate([[0], np.cumsum(U[order])])
    # weights: matching docs 1/N each, one zero-score row carrying the non-matching mass
    w = np.concatenate([np.full(M, 1.0 / N), [(N - M) / N]])
    g = np.array([mem[:, order[e:]].any(1).sum() / N for e in range(n)] + [0.0])
    pop = theory.Population(np.concatenate([S, [0.0]]), w=w, ub=np.concatenate([ub, [0.0]]),
                            ms_groups=(P, g), match=M / N)
    return pop


def predict_one(args):
    ds, qid, ell, terms = args
    pop = query_population(ds, terms)
    out = []
    for d in SUBSETS[ds]:
        for k in KS:
            for a in ("EXH", "MS", "WAND"):
                c = theory.expected_cost(pop, a, d, k, nodes=120)
                co = theory.expected_cost_oracle(pop, a, d, k) if a != "EXH" else c
                out.append((ds, qid, ell, d, k, a, c, co))
    return out


def theory_predictions():
    path = os.path.join(ROOT, "results", "E2_theory_pred.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    jobs = []
    for ds in SUBSETS:
        for line in open(os.path.join(ROOT, "data", "processed", ds, "queries.txt")):
            x = list(map(int, line.split())); jobs.append((ds, x[0], x[1], x[2:]))
    with Pool(2) as p:
        res = p.map(predict_one, jobs, chunksize=8)
    T = pd.DataFrame([r for rr in res for r in rr], columns=["dataset", "qid", "ell", "d", "k", "alg", "pred", "pred_oracle"])
    T.to_csv(path, index=False)
    return T


def fit_loglinear(cm):
    X = np.column_stack([np.ones(len(cm)), np.log(cm.d), np.log(cm.ell), np.log(cm.k)])
    beta, *_ = np.linalg.lstsq(X, np.log(cm.val.values), rcond=None)
    return beta  # a, x, y, z


def gallagher_model(X, c0, c1, x, y, z):
    d, ell, k = X
    return c0 + c1 * (d / 1e5) ** x * ell ** y * (k / 100) ** z


def main():
    D = pd.read_csv(os.path.join(ROOT, "results", "E2_real.tsv"), sep="\t")
    assert D.safe.min() == 1
    D = D[D.ell >= 2]
    # ---------------- 1. theory vs measurement (fixed statistics: real2)
    T = theory_predictions()
    M = D[D.tag == "real2"].copy()
    M["base"] = M.alg.str.replace("+O", "", regex=False)
    M["oracle"] = M.alg.str.endswith("+O")
    J = M[M.base.isin(["EXH", "MS", "WAND"])].merge(T, left_on=["dataset", "qid", "ell", "d", "k", "base"],
                                                     right_on=["dataset", "qid", "ell", "d", "k", "alg"], suffixes=("", "_t"))
    J["predv"] = np.where(J.oracle, J.pred_oracle, J.pred)
    C = J.groupby(["dataset", "alg", "ell", "k", "d"]).agg(meas=("evals", "mean"), pred=("predv", "mean"),
                                                            sd=("evals", "std"), n=("evals", "size")).reset_index()
    C["rel_err"] = (C.meas - C.pred) / C.pred
    C["ci95"] = 1.96 * C.sd / np.sqrt(C.n)
    C["inside"] = (C.meas - C.pred).abs() <= C.ci95
    C.to_csv(os.path.join(ROOT, "results", "E2_theory_vs_meas.csv"), index=False)
    print("E2 theory vs measured (query-mean counts, fixed statistics):")
    print(C.groupby(["dataset", "alg"]).agg(cells=("rel_err", "size"), med_abs_rel=("rel_err", lambda x: np.median(np.abs(x))),
                                            max_abs_rel=("rel_err", lambda x: np.max(np.abs(x))),
                                            inside=("inside", "mean")).round(4).to_string())
    # per-query correlation (log scale) between prediction and measurement
    pq = J[~J.oracle & (J.base != "EXH")]
    r = np.corrcoef(np.log1p(pq.predv), np.log1p(pq.evals))[0, 1]
    print("per-query log-correlation (MS, WAND; all d,k):", round(r, 4))

    # ---------------- 2. exponent fits with query bootstrap
    rng = np.random.default_rng(11)
    rows = []
    for (ds, tag, alg), s in D.groupby(["dataset", "tag", "alg"]):
        for metric in ("evals", "postings", "time_ns"):
            cm = s.groupby(["ell", "k", "d"])[metric].mean().rename("val").reset_index()
            a, x, y, z = fit_loglinear(cm)
            qids = {e: s[s.ell == e].qid.unique() for e in s.ell.unique()}
            piv = s.pivot_table(index=["ell", "qid"], columns=["k", "d"], values=metric)
            bs = []
            for _ in range(300):
                parts = [piv.loc[e].loc[rng.choice(qids[e], len(qids[e]))].mean() for e in sorted(qids)]
                cmb = pd.concat(parts, keys=sorted(qids), names=["ell"]).rename("val").reset_index()
                bs.append(fit_loglinear(cmb)[[1, 2, 3]])
            bs = np.array(bs)
            lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
            slo, shi = np.percentile(bs[:, 0] + bs[:, 2], [2.5, 97.5])
            rows.append(dict(dataset=ds, tag=tag, alg=alg, metric=metric, x=x, x_lo=lo[0], x_hi=hi[0], y=y, y_lo=lo[1], y_hi=hi[1],
                             z=z, z_lo=lo[2], z_hi=hi[2], x_plus_z=x + z, xz_lo=slo, xz_hi=shi))
    F = pd.DataFrame(rows)
    F.to_csv(os.path.join(ROOT, "results", "E2_exponents.csv"), index=False)
    print("\nlog-linear exponent fits (evals):")
    print(F[F.metric == "evals"][["dataset", "tag", "alg", "x", "z", "x_plus_z", "xz_lo", "xz_hi"]].round(3).to_string())

    # theory-implied exponents: same fit applied to predicted cell means
    TP = T.copy()
    rows = []
    for (ds, alg), s in TP.groupby(["dataset", "alg"]):
        for col, lab in (("pred", alg), ("pred_oracle", alg + "+O")):
            if alg == "EXH" and col == "pred_oracle":
                continue
            cm = s.groupby(["ell", "k", "d"])[col].mean().rename("val").reset_index()
            a, x, y, z = fit_loglinear(cm)
            rows.append(dict(dataset=ds, alg=lab, x_theory=x, y_theory=y, z_theory=z, x_plus_z_theory=x + z))
    FT = pd.DataFrame(rows)
    FT.to_csv(os.path.join(ROOT, "results", "E2_exponents_theory.csv"), index=False)
    print("\ntheory-implied exponents:"); print(FT.round(3).to_string())

    # Gallagher nonlinear model on per-query wall time (their setting: subset statistics, real1)
    G = []
    for (ds, alg), s in D[D.tag == "real1"].groupby(["dataset", "alg"]):
        Xv = (s.d.values.astype(float), s.ell.values.astype(float), s.k.values.astype(float))
        yv = s.time_ns.values / 1e6
        try:
            p, _ = curve_fit(gallagher_model, Xv, yv, p0=[0.01, 0.1, 0.8, 0.5, 0.2], bounds=([0, 0, -1, -1, -1], [np.inf, np.inf, 3, 3, 3]),
                             method="trf", maxfev=20000)
            G.append(dict(dataset=ds, alg=alg, c0=p[0], c1=p[1], x=p[2], y=p[3], z=p[4]))
        except RuntimeError as e:
            G.append(dict(dataset=ds, alg=alg, error=str(e)))
    G = pd.DataFrame(G); G.to_csv(os.path.join(ROOT, "results", "E2_gallagher_timefit.csv"), index=False)
    print("\nGallagher-form nonlinear fit, per-query time (ms), subset statistics:"); print(G.round(3).to_string())

    # ---------------- 3. oracle identity on real data
    rows = []
    for (ds, tag), s in D[D.tag.isin(["real2", "real1"])].groupby(["dataset", "tag"]):
        cm = s.groupby(["alg", "ell", "k", "d"]).evals.mean()
        for a in ("MS", "WAND", "BMW"):
            for ell in (2, 3, 4, 5):
                for k in KS:
                    ds_ = SUBSETS[ds]
                    lc = np.log([cm[(a, ell, k, d)] for d in ds_])
                    xs = np.gradient(lc, np.log(ds_))
                    for i, d in enumerate(ds_):
                        rows.append(dict(dataset=ds, tag=tag, alg=a, ell=ell, k=k, d=d, x_meas=xs[i],
                                         oracle_ratio=cm[(a + "+O", ell, k, d)] / cm[(a, ell, k, d)]))
    O = pd.DataFrame(rows)
    Tm = T.groupby(["dataset", "alg", "ell", "k", "d"])[["pred", "pred_oracle"]].mean().reset_index()
    Tm["ratio_theory"] = Tm.pred_oracle / Tm.pred
    O = O.merge(Tm[["dataset", "alg", "ell", "k", "d", "ratio_theory"]], on=["dataset", "alg", "ell", "k", "d"], how="left")
    O.to_csv(os.path.join(ROOT, "results", "E2_oracle_identity.csv"), index=False)
    for tag in ("real2", "real1"):
        s = O[(O.tag == tag) & (O.d > O.groupby("dataset").d.transform("min"))]
        print(f"\noracle identity [{tag}] corr(ratio, x_meas) =", round(np.corrcoef(s.oracle_ratio, s.x_meas)[0, 1], 3),
              "| mean |ratio - x_meas| =", round((s.oracle_ratio - s.x_meas).abs().mean(), 3))
        for a in ("MS", "WAND", "BMW"):
            q = s[s.alg == a]
            print(f"   {a}: corr {np.corrcoef(q.oracle_ratio, q.x_meas)[0, 1]:.3f}, mean|diff| {(q.oracle_ratio - q.x_meas).abs().mean():.3f}")

    # ---------------- E5: docid order
    E = pd.read_csv(os.path.join(ROOT, "results", "E5_order.tsv"), sep="\t")
    assert E.safe.min() == 1
    E = E[E.ell >= 2]
    E["base"] = E.dataset.str.split("_").str[0]
    E["order"] = np.where(E.dataset.str.contains("_orig"), "original", np.where(E.dataset.str.contains("_length"), "length", "random"))
    Em = E.groupby(["base", "order", "alg", "k"]).evals.mean().unstack("order")
    Em["orig_vs_random"] = Em["original"] / Em["random"]; Em["length_vs_random"] = Em["length"] / Em["random"]
    Em.to_csv(os.path.join(ROOT, "results", "E5_order_summary.csv"))
    pr = T.copy(); pr = pr[pr.d == pr.groupby("dataset").d.transform("max")]
    print("\nE5 docid order: mean evals relative to random order")
    print(Em[["random", "original", "length", "orig_vs_random", "length_vs_random"]].round(3).to_string())


if __name__ == "__main__":
    main()
