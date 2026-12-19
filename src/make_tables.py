"""LaTeX tables (manuscript/tables/*.tex) and results/numbers.json (every number quoted in the text)."""
import json, os
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, "results", f)
TD = os.path.join(ROOT, "manuscript", "tables")
NAME = {"MS": "MaxScore", "WAND": "WAND", "BMW": "BMW", "EXH": "Exhaustive"}


def w(name, s):
    os.makedirs(TD, exist_ok=True)
    open(os.path.join(TD, name), "w").write(s)


def main():
    N = {}
    # ---------------- E1
    T = pd.read_csv(R("E1_theory_vs_sim.csv")); H = pd.read_csv(R("E1_homogeneity.csv"))
    X = pd.read_csv(R("E1_exponents.csv")); B = pd.read_csv(R("E1b_recheck.csv"))
    raw = pd.read_csv(R("E1_synth.tsv"), sep="\t", usecols=["safe"])
    N["E1_rows"] = int(len(raw)); N["E1_all_safe"] = bool(raw.safe.min() == 1)
    N["E1_cells"] = int(len(T)); N["E1_inside"] = int(T.inside.sum())
    N["E1_inside_pct"] = round(100 * T.inside.mean(), 1)
    N["E1_median_abs_rel_pct"] = round(100 * T.rel_err.abs().median(), 2)
    N["E1_flagged"] = int(len(B)); N["E1b_inside"] = int(B.inside_E1b.sum())
    rem = B[~B.inside_E1b]
    N["E1b_remaining_abs_rel_pct"] = [round(100 * abs(v), 2) for v in rem.rel_err_E1b]
    N["E1b_max_abs_rel_pct"] = round(100 * B.rel_err_E1b.abs().max(), 2)
    N["E1_consistent_after_recheck"] = int(N["E1_inside"] + N["E1b_inside"])
    for k in (10, 100, 1000):
        s = X[X.k == k]
        N[f"E1_oracle_vs_x_meanabs_k{k}"] = round(float((s.oracle_ratio_sim - s.x_theory).abs().mean()), 3)
    N["E1_oracle_theory_identity_maxdiff"] = float(f"{(X.oracle_ratio_theory - X.x_theory).abs().max():.2e}")
    rows = []
    for a in ("EXH", "MS", "MS+O", "WAND", "WAND+O"):
        s = T[T.alg == a]; h = H[H.alg == a]
        r = dict(alg=a, cells=len(s), med=100 * s.rel_err.abs().median(), p95=100 * np.percentile(s.rel_err.abs(), 95),
                 inside=100 * s.inside.mean(), hmean=h.ratio_sim.mean(), hmin=h.ratio_sim.min(), hmax=h.ratio_sim.max())
        rows.append(r)
        N[f"E1_{a}_median_pct"] = round(r["med"], 2); N[f"E1_{a}_p95_pct"] = round(r["p95"], 2)
        N[f"E1_{a}_hom_mean"] = round(r["hmean"], 3); N[f"E1_{a}_hom_range"] = [round(r["hmin"], 3), round(r["hmax"], 3)]
    for a in ("BMW", "BMW+O"):
        h = H[H.alg == a]
        N[f"E1_{a}_hom_mean"] = round(h.ratio_sim.mean(), 3); N[f"E1_{a}_hom_range"] = [round(h.ratio_sim.min(), 3), round(h.ratio_sim.max(), 3)]
    lab = lambda a: NAME[a.replace("+O", "")] + (" + oracle $\\theta_0$" if a.endswith("+O") else "")
    t = ["\\begin{tabular}{lrrrrc}", "\\toprule",
         "Algorithm & Cells & Median $|\\epsilon|$ (\\%) & 95th pct.\\ $|\\epsilon|$ (\\%) & Inside 95\\% CI (\\%) & $\\frac{C(10N,10k)}{10\\,C(N,k)}$ mean [min, max] \\\\", "\\midrule"]
    for r in rows:
        t.append(f"{lab(r['alg'])} & {r['cells']} & {r['med']:.2f} & {r['p95']:.2f} & {r['inside']:.1f} & {r['hmean']:.3f} [{r['hmin']:.3f}, {r['hmax']:.3f}] \\\\")
    t += ["\\bottomrule", "\\end{tabular}"]
    w("tab_e1.tex", "\n".join(t))

    # ---------------- E2
    C = pd.read_csv(R("E2_theory_vs_meas.csv")); F = pd.read_csv(R("E2_exponents.csv"))
    FT = pd.read_csv(R("E2_exponents_theory.csv")); O = pd.read_csv(R("E2_oracle_identity.csv"))
    meta = {ds: json.load(open(os.path.join(ROOT, "data", "processed", ds, "meta.json"))) for ds in ("agnews", "dbpedia")}
    for ds in meta:
        N[f"{ds}_N"] = meta[ds]["N"]; N[f"{ds}_postings"] = meta[ds]["postings"]; N[f"{ds}_V"] = meta[ds]["V"]
    raw2 = pd.read_csv(R("E2_real.tsv"), sep="\t", usecols=["safe"]); N["E2_rows"] = int(len(raw2)); N["E2_all_safe"] = bool(raw2.safe.min() == 1)
    raw5 = pd.read_csv(R("E5_order.tsv"), sep="\t", usecols=["safe"]); N["E5_rows"] = int(len(raw5)); N["E5_all_safe"] = bool(raw5.safe.min() == 1)
    N["E2_cells"] = int(len(C)); N["E2_inside_pct"] = round(100 * C.inside.mean(), 1)
    t = ["\\begin{tabular}{llrrrrr}", "\\toprule",
         "Collection & Algorithm & Cells & Median $|\\epsilon|$ (\\%) & Max $|\\epsilon|$ (\\%) & Mean $\\epsilon$ (\\%) & Inside 95\\% CI (\\%) \\\\", "\\midrule"]
    for (ds, a), s in C.groupby(["dataset", "alg"]):
        med, mx, bias, ins = 100 * s.rel_err.abs().median(), 100 * s.rel_err.abs().max(), 100 * s.rel_err.mean(), 100 * s.inside.mean()
        t.append(f"{ {'agnews': 'AG News', 'dbpedia': 'DBpedia'}[ds]} & {lab(a)} & {len(s)} & {med:.2f} & {mx:.2f} & {bias:+.2f} & {ins:.1f} \\\\")
        N[f"E2_{ds}_{a}_median_pct"] = round(med, 2); N[f"E2_{ds}_{a}_max_pct"] = round(mx, 2); N[f"E2_{ds}_{a}_bias_pct"] = round(bias, 2)
        N[f"E2_{ds}_{a}_inside_pct"] = round(ins, 1)
    t += ["\\bottomrule", "\\end{tabular}"]
    w("tab_e2_theory.tex", "\n".join(t))
    Fe = F[F.metric == "evals"]
    t = ["\\begin{tabular}{llcccccc}", "\\toprule",
         " & & \\multicolumn{3}{c}{Fixed index statistics} & \\multicolumn{2}{c}{Theory (Thm 3)} & Per-subset stats \\\\",
         "\\cmidrule(lr){3-5}\\cmidrule(lr){6-7}\\cmidrule(lr){8-8}",
         "Collection & Algorithm & $x$ & $z$ & $x+z$ & $x$ & $z$ & $x+z$ \\\\", "\\midrule"]
    for ds in ("agnews", "dbpedia"):
        for a in ("EXH", "MS", "WAND", "BMW", "MS+O", "WAND+O", "BMW+O"):
            r2 = Fe[(Fe.dataset == ds) & (Fe.tag == "real2") & (Fe.alg == a)].iloc[0]
            r1 = Fe[(Fe.dataset == ds) & (Fe.tag == "real1") & (Fe.alg == a)].iloc[0]
            tt = FT[(FT.dataset == ds) & (FT.alg == a)]
            th = (f"{tt.x_theory.iloc[0]:.3f} & {tt.z_theory.iloc[0]:.3f}" if len(tt) else "-- & --")
            ci = lambda v, lo, hi: f"{v:.3f} {{\\scriptsize[{lo:.3f}, {hi:.3f}]}}"
            t.append(f"{ {'agnews': 'AG News', 'dbpedia': 'DBpedia'}[ds]} & {lab(a)} & {ci(r2.x, r2.x_lo, r2.x_hi)} & {ci(r2.z, r2.z_lo, r2.z_hi)} & "
                     f"{ci(r2.x_plus_z, r2.xz_lo, r2.xz_hi)} & {th} & {ci(r1.x_plus_z, r1.xz_lo, r1.xz_hi)} \\\\")
            for tag, r in (("fixed", r2), ("subset", r1)):
                N[f"E2_{ds}_{a}_{tag}_x"] = round(r.x, 3); N[f"E2_{ds}_{a}_{tag}_z"] = round(r.z, 3)
                N[f"E2_{ds}_{a}_{tag}_xz"] = round(r.x_plus_z, 3); N[f"E2_{ds}_{a}_{tag}_xz_ci"] = [round(r.xz_lo, 3), round(r.xz_hi, 3)]
                N[f"E2_{ds}_{a}_{tag}_x_ci"] = [round(r.x_lo, 3), round(r.x_hi, 3)]
            if len(tt):
                N[f"E2_{ds}_{a}_theory_x"] = round(tt.x_theory.iloc[0], 3); N[f"E2_{ds}_{a}_theory_z"] = round(tt.z_theory.iloc[0], 3)
                N[f"E2_{ds}_{a}_theory_xz"] = round(tt.x_plus_z_theory.iloc[0], 3)
        t.append("\\midrule" if ds == "agnews" else "")
    t += ["\\bottomrule", "\\end{tabular}"]
    w("tab_e2_exponents.tex", "\n".join(t).replace("\\midrule\n\\bottomrule", "\\bottomrule"))
    for tag in ("real2", "real1"):
        s = O[(O.tag == tag) & (O.d > O.groupby("dataset").d.transform("min"))]
        N[f"E2_oracle_{tag}_corr"] = round(float(np.corrcoef(s.oracle_ratio, s.x_meas)[0, 1]), 3)
        N[f"E2_oracle_{tag}_meanabs"] = round(float((s.oracle_ratio - s.x_meas).abs().mean()), 3)
        for a in ("MS", "WAND", "BMW"):
            q = s[s.alg == a]
            N[f"E2_oracle_{tag}_{a}_corr"] = round(float(np.corrcoef(q.oracle_ratio, q.x_meas)[0, 1]), 3)
            N[f"E2_oracle_{tag}_{a}_meanabs"] = round(float((q.oracle_ratio - q.x_meas).abs().mean()), 3)
        N[f"E2_oracle_{tag}_points"] = int(len(s))
    # largest oracle speed-ups observed (fixed statistics, full collections)
    s = O[(O.tag == "real2") & (O.d == O.groupby("dataset").d.transform("max"))]
    for a in ("MS", "WAND", "BMW"):
        q = s[s.alg == a]
        N[f"E2_{a}_max_oracle_speedup_full"] = round(float((1 / q.oracle_ratio).max()), 2)

    # ---------------- E5
    E = pd.read_csv(R("E5_order_summary.csv"))
    t = ["\\begin{tabular}{llrrrrrr}", "\\toprule",
         " & & \\multicolumn{3}{c}{Original order / random} & \\multicolumn{3}{c}{Longest-first / random} \\\\",
         "\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}", "Collection & Algorithm & $k{=}10$ & $100$ & $1000$ & $k{=}10$ & $100$ & $1000$ \\\\", "\\midrule"]
    for ds in ("agnews", "dbpedia"):
        for a in ("MS", "WAND", "BMW", "MS+O", "WAND+O", "BMW+O"):
            q = E[(E.base == ds) & (E.alg == a)].sort_values("k")
            t.append(f"{ {'agnews': 'AG News', 'dbpedia': 'DBpedia'}[ds]} & {lab(a)} & " + " & ".join(f"{v:.3f}" for v in q.orig_vs_random) + " & "
                     + " & ".join(f"{v:.3f}" for v in q.length_vs_random) + " \\\\")
            N[f"E5_{ds}_{a}_orig"] = [round(v, 3) for v in q.orig_vs_random]; N[f"E5_{ds}_{a}_length"] = [round(v, 3) for v in q.length_vs_random]
        if ds == "agnews":
            t.append("\\midrule")
    t += ["\\bottomrule", "\\end{tabular}"]
    w("tab_e5.tex", "\n".join(t))

    # ---------------- E0
    F0 = pd.read_csv(R("E0_fa_exponents.csv")); C0 = pd.read_csv(R("E0_fa_cells.csv")); D0 = pd.read_csv(R("E0_fa.csv"))
    N["E0_runs"] = int(len(D0)); N["E0_cells"] = int(len(C0)); N["E0_inside"] = int(C0.inside95.sum())
    N["E0_mean_rel_by_mk_maxabs_pct"] = round(100 * C0.groupby(["m", "k"]).rel_err.mean().abs().max(), 2)
    t = ["\\begin{tabular}{lcccccc}", "\\toprule",
         "$m$ & $x$ (FA) & claimed $\\frac{m-1}{m}$ & $z$ (FA) & finite-$k$ law $z$ & $x+z$ (FA) & $x+z$ (TA) \\\\", "\\midrule"]
    for m in (2, 3, 4):
        fa = F0[(F0.m == m) & (F0.alg == "FA")].iloc[0]; ta = F0[(F0.m == m) & (F0.alg == "TA")].iloc[0]
        t.append(f"{m} & {fa.x:.3f} [{fa.x_lo:.3f}, {fa.x_hi:.3f}] & {(m - 1) / m:.3f} & {fa.z:.3f} [{fa.z_lo:.3f}, {fa.z_hi:.3f}] & {fa.z_exactlaw:.3f} & "
                 f"{fa.x_plus_z:.3f} [{fa.xz_lo:.3f}, {fa.xz_hi:.3f}] & {ta.x_plus_z:.3f} [{ta.xz_lo:.3f}, {ta.xz_hi:.3f}] \\\\")
        for nm, r in (("FA", fa), ("TA", ta)):
            for c in ("x", "x_lo", "x_hi", "z", "z_lo", "z_hi", "x_plus_z", "xz_lo", "xz_hi"):
                N[f"E0_{nm}_m{m}_{c}"] = round(float(r[c]), 3)
        N[f"E0_FA_m{m}_z_law"] = round(float(fa.z_exactlaw), 3)
    t += ["\\bottomrule", "\\end{tabular}"]
    w("tab_e0.tex", "\n".join(t))

    # ---------------- E6 (timing)
    if os.path.exists(R("E6_time_exponents.csv")):
        X6 = pd.read_csv(R("E6_time_exponents.csv")); C6 = pd.read_csv(R("E6_time_vs_counts.csv")); O6 = pd.read_csv(R("E6_oracle_time.csv"))
        raw6 = pd.read_csv(R("E6_timing.tsv"), sep="\t", usecols=["safe"]); N["E6_rows"] = int(len(raw6)); N["E6_all_safe"] = bool(raw6.safe.min() == 1)
        t = ["\\begin{tabular}{llccccccc}", "\\toprule",
             " & & & \\multicolumn{3}{c}{Size exponent $x$} & \\multicolumn{2}{c}{Depth exponent $z$} & Oracle speed-up \\\\",
             "\\cmidrule(lr){4-6}\\cmidrule(lr){7-8}\\cmidrule(lr){9-9}",
             "Collection & Algorithm & $R^2$ & time & evaluations & theory & time & evaluations & time / evaluations \\\\", "\\midrule"]
        for ds in ("agnews", "dbpedia"):
            for a in ("MS", "WAND", "BMW"):
                x = X6[(X6.dataset == ds) & (X6.alg == a)].iloc[0]; c = C6[(C6.dataset == ds) & (C6.alg == a)].iloc[0]
                o = O6[(O6.dataset == ds) & (O6.alg == a)]
                th = f"{x.x_theory:.3f}" if not np.isnan(x.x_theory) else "--"
                t.append(f"{ {'agnews': 'AG News', 'dbpedia': 'DBpedia'}[ds]} & {NAME[a]} & {c.r2_all_counts:.2f} & {x.x_time:.3f} {{\\scriptsize[{x.x_time_lo:.3f}, {x.x_time_hi:.3f}]}} & "
                         f"{x.x_evals:.3f} & {th} & {x.z_time:.3f} & {x.z_evals:.3f} & {o.speedup_time.mean():.2f} / {o.speedup_evals.mean():.2f} \\\\")
                N[f"E6_{ds}_{a}_r2"] = round(c.r2_all_counts, 3); N[f"E6_{ds}_{a}_x_time"] = round(x.x_time, 3); N[f"E6_{ds}_{a}_z_time"] = round(x.z_time, 3)
                N[f"E6_{ds}_{a}_xz_time"] = round(x.x_time + x.z_time, 3)
                if a in ("WAND", "BMW"):
                    N[f"E6_{ds}_{a}_x_pivots"] = round(x.x_pivots, 3)
                N[f"E6_{ds}_{a}_oracle_time_mean"] = round(o.speedup_time.mean(), 2); N[f"E6_{ds}_{a}_oracle_time_max"] = round(o.speedup_time.max(), 2)
                N[f"E6_{ds}_{a}_oracle_evals_mean"] = round(o.speedup_evals.mean(), 2)
            if ds == "agnews":
                t.append("\\midrule")
        t += ["\\bottomrule", "\\end{tabular}"]
        w("tab_e6.tex", "\n".join(t))
    json.dump(N, open(R("numbers.json"), "w"), indent=1)
    print(json.dumps(N, indent=0)[:3000])


if __name__ == "__main__":
    main()
