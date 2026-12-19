"""Figures fig1-fig7 (PDF + PNG) from results/*.csv.  Colours: validated categorical palette
(slot 1 blue = MaxScore, slot 2 orange = WAND, slot 3 aqua = BMW; exhaustive in neutral grey);
oracle-threshold variants are drawn with hollow markers / dashed lines (secondary encoding)."""
import os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
R = lambda f: os.path.join(ROOT, "results", f)
FIG = os.path.join(ROOT, "figures")
COL = {"MS": "#257de0", "WAND": "#f47230", "BMW": "#00b894", "EXH": "#7a7a7a"}
NAME = {"MS": "MaxScore", "WAND": "WAND", "BMW": "BMW", "EXH": "Exhaustive"}
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 7,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e6e6", "grid.linewidth": 0.5, "lines.linewidth": 1.2,
                     "savefig.dpi": 300, "font.family": "DejaVu Sans"})


def save(fig, name):
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, name + ".pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(FIG, name + ".png"), bbox_inches="tight")
    plt.close(fig)


def fig1():
    T = pd.read_csv(R("E1_theory_vs_sim.csv"))
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.9))
    ax = axs[0]
    for a in ("EXH", "MS", "WAND"):
        for orc in (False, True):
            s = T[T.alg == (a + "+O" if orc else a)]
            if a == "EXH" and orc:
                continue
            ax.scatter(s.theory, s.sim, s=10, facecolors="none" if orc else COL[a], edgecolors=COL[a], linewidths=0.7,
                       label=NAME[a] + (" (oracle θ₀)" if orc else ""))
    lim = [T.theory.min() * 0.7, T.theory.max() * 1.4]
    ax.plot(lim, lim, color="#333333", lw=0.7, zorder=0)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("Predicted E C (Theorem 3 / Theorem 4)"); ax.set_ylabel("Simulated mean work")
    ax.set_title("(a) 420 synthetic cells, N = 10⁴…10⁷")
    ax.legend(frameon=False, loc="upper left", markerscale=1.2)
    ax = axs[1]
    T["abs"] = 100 * T.rel_err.abs()
    for a, m in (("MS", "o"), ("WAND", "s")):
        for orc in (False, True):
            s = T[T.alg == (a + "+O" if orc else a)]
            ax.scatter(s.N * (1.08 if orc else 1.0), s["abs"].clip(lower=1e-3), s=9, marker=m,
                       facecolors="none" if orc else COL[a], edgecolors=COL[a], linewidths=0.7)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Collection size N"); ax.set_ylabel("|relative error| (%)")
    ax.set_title("(b) Error by N (stage 1, before re-check)")
    fig.tight_layout(); save(fig, "fig1_theory_vs_sim")


def fig2():
    import theory
    from exp_synth import CONFIGS
    X = pd.read_csv(R("E1_exponents.csv"))
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.8), sharey=True)
    for ax, a in zip(axs, ("MS", "WAND")):
        pop = theory.model_population(*CONFIGS["SB"], seed=0)
        for k, ls in ((10, ":"), (100, "--"), (1000, "-")):
            Ns = np.unique(np.round(np.geomspace(10 * k, 1e7, 50)).astype(int))
            xs = [n * theory.marginal(pop, a, n, k) / theory.expected_cost(pop, a, n, k, nodes=400) for n in Ns]
            ax.plot(Ns / k, xs, ls, color=COL[a], label=f"theory, k={k}")
            s = X[(X.cfg == "SB") & (X.alg == a) & (X.k == k)]
            ax.scatter(s.N / k, s.oracle_ratio_sim, s=12, marker="o", facecolors="none", edgecolors="#333333", linewidths=0.6,
                       label="simulated C*/C" if k == 10 else None)
        ax.set_xscale("log"); ax.set_xlabel("N / k"); ax.set_title(f"{NAME[a]}, model SB")
        ax.set_ylim(0, 1.05)
    axs[0].set_ylabel("Collection-size exponent x(N,k)")
    axs[0].legend(frameon=False, loc="lower left")
    fig.tight_layout(); save(fig, "fig2_exponent_collapse")


def fig3():
    X = pd.read_csv(R("E1_exponents.csv"))
    O = pd.read_csv(R("E2_oracle_identity.csv"))
    O = O[(O.tag == "real2") & (O.d > O.groupby("dataset").d.transform("min")) & (O.d < O.groupby("dataset").d.transform("max"))]
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.9))
    ax = axs[0]
    for a in ("MS", "WAND"):
        s = X[X.alg == a]
        ax.scatter(s.x_theory, s.oracle_ratio_sim, s=9, color=COL[a], label=NAME[a])
    ax.plot([0, 1], [0, 1], color="#333333", lw=0.7, zorder=0)
    ax.set_xlabel("x from Theorem 3 (N·marginal / E C)"); ax.set_ylabel("Simulated C*/C")
    ax.set_title("(a) Synthetic (E1)"); ax.legend(frameon=False)
    ax = axs[1]
    for a in ("MS", "WAND", "BMW"):
        s = O[O.alg == a]
        ax.scatter(s.x_meas, s.oracle_ratio, s=9, color=COL[a], label=NAME[a] + (" (not covered by theory)" if a == "BMW" else ""))
    ax.plot([0, 1], [0, 1], color="#333333", lw=0.7, zorder=0)
    ax.set_xlabel("Measured local exponent x (nested subsets)"); ax.set_ylabel("Measured C*/C")
    ax.set_title("(b) AG News + DBpedia (E2, fixed statistics)"); ax.legend(frameon=False, loc="upper left")
    for ax in axs:
        ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.02)
    fig.tight_layout(); save(fig, "fig3_oracle_identity")


def fig4():
    D = pd.read_csv(R("E2_theory_vs_meas.csv"))
    E = pd.read_csv(R("E2_real.tsv"), sep="\t", usecols=["dataset", "tag", "ell", "d", "k", "alg", "evals"])
    E = E[(E.tag == "real2") & (E.ell == 3) & (E.dataset == "dbpedia") & (E.alg == "BMW")]
    bm = E.groupby(["k", "d"]).evals.mean()
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.5), sharey=True)
    for ax, k in zip(axs, (10, 100, 1000)):
        s = D[(D.dataset == "dbpedia") & (D.ell == 3) & (D.k == k)]
        for a in ("EXH", "MS", "WAND"):
            q = s[s.alg == a].sort_values("d")
            ax.plot(q.d, q.pred, "-", color=COL[a], lw=1.0)
            ax.scatter(q.d, q.meas, s=12, color=COL[a], label=NAME[a])
        b = bm.loc[k]
        ax.scatter(b.index, b.values, s=12, marker="^", color=COL["BMW"], label="BMW (measured only)")
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Subset size d"); ax.set_title(f"DBpedia, ℓ = 3, k = {k}")
    axs[0].set_ylabel("Documents evaluated (mean)"); axs[0].legend(frameon=False, loc="upper left")
    fig.tight_layout(); save(fig, "fig4_real_scaling")


def fig5():
    F = pd.read_csv(R("E2_exponents.csv")); FT = pd.read_csv(R("E2_exponents_theory.csv"))
    F = F[F.metric == "evals"]
    algs = ["MS", "WAND", "BMW"]
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.7), sharey=True)
    for ax, ds in zip(axs, ("agnews", "dbpedia")):
        for i, a in enumerate(algs):
            for j, (tag, mk) in enumerate((("real2", "o"), ("real1", "s"))):
                r = F[(F.dataset == ds) & (F.tag == tag) & (F.alg == a)].iloc[0]
                y = i + (j - 0.5) * 0.28
                ax.errorbar(r.x, y, xerr=[[r.x - r.x_lo], [r.x_hi - r.x]], fmt=mk, color=COL[a], ms=4, lw=0.8,
                            mfc=COL[a] if tag == "real2" else "white")
                ax.errorbar(r.z, y, xerr=[[r.z - r.z_lo], [r.z_hi - r.z]], fmt=mk, color=COL[a], ms=4, lw=0.8, alpha=0.55,
                            mfc=COL[a] if tag == "real2" else "white")
            t = FT[(FT.dataset == ds) & (FT.alg == a)]
            if len(t):
                ax.plot([t.x_theory.iloc[0]] * 2, [i - 0.35, i + 0.35], color="#333333", lw=1.2)
                ax.plot([t.z_theory.iloc[0]] * 2, [i - 0.35, i + 0.35], color="#333333", lw=1.2)
        ax.set_yticks(range(3)); ax.set_yticklabels([NAME[a] for a in algs])
        ax.set_xlim(0, 1.0); ax.set_xlabel("exponent (left cluster z = depth, right cluster x = size)")
        ax.set_title({"agnews": "AG News", "dbpedia": "DBpedia"}[ds])
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", color="#555555", label="fixed index statistics"),
         Line2D([], [], marker="s", ls="", color="#555555", mfc="white", label="per-subset statistics"),
         Line2D([], [], color="#333333", lw=1.2, label="theory (Thm 3, fixed statistics)")]
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.legend(handles=h, frameon=False, loc="lower center", ncol=3)
    save(fig, "fig5_exponents")


def fig6():
    E = pd.read_csv(R("E5_order_summary.csv"))
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.5), sharey=True)
    for ax, ds in zip(axs, ("agnews", "dbpedia")):
        s = E[E.base == ds]
        algs = ["MS", "WAND", "BMW", "MS+O", "WAND+O", "BMW+O"]
        for i, a in enumerate(algs):
            q = s[s.alg == a].sort_values("k")
            base = a.replace("+O", "")
            for j, (col, mk) in enumerate((("orig_vs_random", "o"), ("length_vs_random", "D"))):
                ax.scatter(np.arange(3) * 7 + i + 0.0 + j * 0.3, q[col], marker=mk, s=12,
                           color=COL[base] if not a.endswith("+O") else "white", edgecolors=COL[base], linewidths=0.8)
        ax.axhline(1, color="#333333", lw=0.7)
        ax.set_xticks(np.arange(3) * 7 + 2.6); ax.set_xticklabels(["k=10", "k=100", "k=1000"])
        ax.set_title({"agnews": "AG News", "dbpedia": "DBpedia"}[ds])
    axs[0].set_ylabel("Work relative to random docid order")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", color=COL[a], label=NAME[a]) for a in ("MS", "WAND", "BMW")] + \
        [Line2D([], [], marker="o", ls="", color="#777777", label="original (class-grouped) order"),
         Line2D([], [], marker="D", ls="", color="#777777", label="longest-first order"),
         Line2D([], [], marker="o", ls="", color="#777777", mfc="white", label="hollow: oracle θ₀")]
    fig.tight_layout(rect=(0, 0.16, 1, 1))
    fig.legend(handles=h, frameon=False, loc="lower center", ncol=3)
    save(fig, "fig6_docid_order")


def fig7():
    from scipy.special import gammaln
    C = pd.read_csv(R("E0_fa_cells.csv"))
    fig, ax = plt.subplots(figsize=(3.5, 2.7))
    pal = {2: COL["MS"], 3: COL["WAND"], 4: COL["BMW"]}
    for m in (2, 3, 4):
        for k, mk in ((1, "v"), (10, "o"), (100, "s")):
            s = C[(C.m == m) & (C.k == k)].sort_values("N")
            Ns = np.geomspace(1e4, 1e6, 50)
            pred = Ns * np.exp(gammaln(k + 1 / m) - gammaln(k) + gammaln(Ns + 1) - gammaln(Ns + 1 + 1 / m))
            ax.plot(Ns, pred, color=pal[m], lw=0.8)
            ax.scatter(s.N, s["mean"], s=10, marker=mk, color=pal[m], label=f"m={m}" if k == 10 else None)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Objects N"); ax.set_ylabel("FA sorted-access depth (mean)")
    ax.set_title("FA: simulation vs exact finite-k law")
    ax.legend(frameon=False, loc="upper left", title="markers: k=1 ▽, 10 ○, 100 □", title_fontsize=6.5)
    fig.tight_layout(); save(fig, "fig7_fa_reproduction")


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, fig4, fig5, fig6, fig7):
        f(); print("ok", f.__name__)
