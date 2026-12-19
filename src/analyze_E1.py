"""Analyse E1 (synthetic): Theorem 3 / Corollary 5 predictions vs engine counts; homogeneity;
local exponents and the oracle identity C*/C ~ x.   Writes results/E1_*.csv
"""
import os, sys
import numpy as np, pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import theory
from exp_synth import CONFIGS

ALGS = ["EXH", "MS", "WAND"]
NODES = 2000   # quadrature nodes in i; numerical error assessed in docs/implementation_verification.md


def main():
    d = pd.read_csv(os.path.join(ROOT, "results", "E1_synth.tsv"), sep="\t")
    assert d.safe.min() == 1
    g = d.groupby(["cfg", "N", "k", "alg"]).evals.agg(["mean", "std", "count"]).reset_index()
    g["ci95"] = stats.t.ppf(0.975, g["count"] - 1) * g["std"] / np.sqrt(g["count"])
    rows = []
    pops = {c: theory.model_population(*CONFIGS[c], seed=0) for c in CONFIGS}
    for _, r in g.iterrows():
        a = r.alg.replace("+O", "")
        if a not in ALGS:
            continue
        pop = pops[r.cfg]
        th = theory.expected_cost_oracle(pop, a, r.N, r.k) if r.alg.endswith("+O") else theory.expected_cost(pop, a, r.N, r.k, nodes=2000)
        rows.append(dict(cfg=r.cfg, N=r.N, k=r.k, alg=r.alg, sim=r["mean"], ci95=r.ci95, n=r["count"], theory=th,
                         rel_err=(r["mean"] - th) / th, inside=abs(r["mean"] - th) <= r.ci95))
    T = pd.DataFrame(rows)
    T.to_csv(os.path.join(ROOT, "results", "E1_theory_vs_sim.csv"), index=False)
    print("cells", len(T), "| inside 95% CI:", T.inside.mean().round(3),
          "| max |rel err| %:", (100 * T.rel_err.abs().max()).round(2),
          "| median |rel err| %:", (100 * T.rel_err.abs().median()).round(2))
    print(T.groupby("alg").rel_err.agg(lambda x: 100 * np.abs(x).max()).round(2).rename("max|rel err|%"))

    # homogeneity: C(10N,10k) / (10 C(N,k))
    m = g.set_index(["cfg", "N", "k", "alg"])["mean"]
    H = []
    for (cfg, N, k, alg), v in m.items():
        N2 = {10_000: 100_000, 31_623: 316_228, 100_000: 1_000_000, 316_228: 3_162_278, 1_000_000: 10_000_000}.get(N)
        if N2 and (cfg, N2, 10 * k, alg) in m.index:
            pop = pops[cfg]; a = alg.replace("+O", "")
            th = np.nan
            if a in ALGS:
                f = theory.expected_cost_oracle if alg.endswith("+O") else theory.expected_cost
                th = (f(pop, a, N2, 10 * k) / (10 * f(pop, a, N, k)) if alg.endswith('+O') else theory.expected_cost(pop, a, N2, 10 * k, nodes=NODES) / (10 * theory.expected_cost(pop, a, N, k, nodes=NODES)))
            H.append(dict(cfg=cfg, N=N, k=k, alg=alg, ratio_sim=m[(cfg, N2, 10 * k, alg)] / (10 * v), ratio_theory=th))
    H = pd.DataFrame(H)
    H.to_csv(os.path.join(ROOT, "results", "E1_homogeneity.csv"), index=False)
    print("homogeneity ratio C(10N,10k)/(10C(N,k)) by alg (sim): ")
    print(H.groupby("alg").ratio_sim.describe()[["count", "mean", "min", "max"]].round(3))

    # local exponents and oracle identity
    X = []
    for cfg in CONFIGS:
        pop = pops[cfg]
        for k in (10, 100, 1000):
            for a in ("MS", "WAND"):
                Ns = sorted(g[(g.cfg == cfg) & (g.k == k) & (g.alg == a)].N)
                for N in Ns:
                    c_th = theory.expected_cost(pop, a, N, k, nodes=NODES)
                    x_th = N * theory.marginal(pop, a, N, k) / c_th
                    ratio_th = theory.expected_cost_oracle(pop, a, N, k) / c_th
                    ratio_sim = m[(cfg, N, k, a + "+O")] / m[(cfg, N, k, a)]
                    X.append(dict(cfg=cfg, k=k, alg=a, N=N, x_theory=x_th, oracle_ratio_theory=ratio_th,
                                  oracle_ratio_sim=ratio_sim))
    X = pd.DataFrame(X)
    # empirical local slope (central difference on the half-decade grid)
    X["x_sim"] = np.nan
    for (cfg, k, a), s in X.groupby(["cfg", "k", "alg"]):
        s = s.sort_values("N")
        lc = np.log([m[(cfg, n, k, a)] for n in s.N]); ln = np.log(s.N.values)
        xs = np.gradient(lc, ln)
        X.loc[s.index, "x_sim"] = xs
    X.to_csv(os.path.join(ROOT, "results", "E1_exponents.csv"), index=False)
    print("oracle ratio vs x (theory):  corr", np.corrcoef(X.oracle_ratio_theory, X.x_theory)[0, 1].round(3),
          " mean |diff|", (X.oracle_ratio_theory - X.x_theory).abs().mean().round(3))
    print("oracle ratio (sim) vs x (sim slope): corr", np.corrcoef(X.oracle_ratio_sim, X.x_sim)[0, 1].round(3),
          " mean |diff|", (X.oracle_ratio_sim - X.x_sim).abs().mean().round(3))
    for kk in (10, 100, 1000):
        s = X[X.k == kk]
        print(f"  k={kk}: mean |ratio_sim - x_theory| = {(s.oracle_ratio_sim - s.x_theory).abs().mean():.3f}")


if __name__ == "__main__":
    main()
