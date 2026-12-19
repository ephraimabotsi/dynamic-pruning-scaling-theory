"""Audit: every quantitative claim in manuscript.tex / abstract.tex is recomputed from results/."""
import json, os, re
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = json.load(open(os.path.join(ROOT, "results", "numbers.json")))
TEX = open(os.path.join(ROOT, "manuscript", "manuscript.tex")).read() + open(os.path.join(ROOT, "manuscript", "abstract.tex")).read()
fails = []


def claim(text, ok, why=""):
    present = text in TEX
    if not present or not ok:
        fails.append((text, present, ok, why))


ds = ("agnews", "dbpedia")
r3 = lambda v: f"{v:.3f}"
# abstract
claim("420 configurations", N["E1_cells"] == 420)
claim("1.2 million safe query executions", N["E2_rows"] == 1209600 and N["E2_all_safe"])
meds = [N[f"E2_{d}_{a}_median_pct"] for d in ds for a in ("EXH", "MS", "WAND", "MS+O", "WAND+O")]
claim("median errors of 0.05--1.0\\%", abs(min(meds) - 0.05) < 1e-9 and abs(max(meds) - 1.0) < 1e-9, str(meds))
gap = max(abs(N[f"E2_{d}_{a}_fixed_{c}"] - N[f"E2_{d}_{a}_theory_{c}"]) for d in ds for a in ("EXH", "MS", "WAND", "MS+O", "WAND+O") for c in "xz")
claim("within 0.013", round(gap, 3) == 0.013, str(gap))
claim("correlation 0.997", N["E2_oracle_real2_corr"] == 0.997)
# E0
for m, x, z, zl in ((2, "0.502", "0.523", "0.526"), (3, "0.666", "0.358", "0.358"), (4, "0.744", "0.270", "0.271")):
    claim(x, r3(N[f"E0_FA_m{m}_x"]) == x); claim(z, r3(N[f"E0_FA_m{m}_z"]) == z); claim(zl, r3(N[f"E0_FA_m{m}_z_law"]) == zl)
claim("at most 1.55\\%", N["E0_mean_rel_by_mk_maxabs_pct"] == 1.55)
claim("Thirty-six of the 45 cells", N["E0_inside"] == 36 and N["E0_cells"] == 45)
ta = [N[f"E0_TA_m{m}_x_plus_z"] for m in (2, 3, 4)]
claim("sum to 1.01--1.03", min(ta) >= 1.005 and max(ta) < 1.035, str(ta))
# E1
claim("33,432 simulated runs", N["E1_rows"] == 33432 and N["E1_all_safe"])
claim("median absolute error is 0.13\\%", N["E1_median_abs_rel_pct"] == 0.13)
claim("385 of 420 cells (91.7\\%)", N["E1_inside"] == 385 and N["E1_inside_pct"] == 91.7)
claim("33 of the 35 flagged", N["E1b_inside"] == 33 and N["E1_flagged"] == 35)
claim("0.35\\% and 0.24\\%", N["E1b_remaining_abs_rel_pct"] == [0.35, 0.24])
claim("$1.000$, $1.003$ and $1.004$", (N["E1_EXH_hom_mean"], N["E1_MS_hom_mean"], N["E1_WAND_hom_mean"]) == (1.0, 1.003, 1.004))
claim("gives $1.009$", N["E1_BMW_hom_mean"] == 1.009)
claim("0.009, 0.004 and 0.002", (N["E1_oracle_vs_x_meanabs_k10"], N["E1_oracle_vs_x_meanabs_k100"], N["E1_oracle_vs_x_meanabs_k1000"]) == (0.009, 0.004, 0.002))
# E2
claim("99.4\\% of the 720 cells", N["E2_inside_pct"] == 99.4 and N["E2_cells"] == 720)
claim("0.05--0.10\\% for exhaustive", [N[f"E2_{d}_EXH_median_pct"] for d in ds] == [0.1, 0.05])
claim("0.21--0.26\\% for MaxScore", sorted(N[f"E2_{d}_MS_median_pct"] for d in ds) == [0.21, 0.26])
claim("0.29--0.33\\% for WAND", sorted(N[f"E2_{d}_WAND_median_pct"] for d in ds) == [0.29, 0.33])
claim("5.4\\% for WAND", round(max(N[f"E2_{d}_WAND_max_pct"] for d in ds), 1) == 5.4)
claim("10.5\\% for oracle WAND", round(max(N[f"E2_{d}_WAND+O_max_pct"] for d in ds), 1) == 10.5)
claim("$x=0.819$ and $0.801$", (N["E2_agnews_MS_fixed_x"], N["E2_dbpedia_MS_fixed_x"]) == (0.819, 0.801))
claim("WAND $0.649$ and $0.636$", (N["E2_agnews_WAND_fixed_x"], N["E2_dbpedia_WAND_fixed_x"]) == (0.649, 0.636))
claim("BMW $0.596$ and $0.551$", (N["E2_agnews_BMW_fixed_x"], N["E2_dbpedia_BMW_fixed_x"]) == (0.596, 0.551))
claim("$0.819$, $0.801$, $0.654$ and $0.638$", (N["E2_agnews_MS_theory_x"], N["E2_dbpedia_MS_theory_x"], N["E2_agnews_WAND_theory_x"], N["E2_dbpedia_WAND_theory_x"]) == (0.819, 0.801, 0.654, 0.638))
xz = [N[f"E2_{d}_{a}_fixed_xz"] for d in ds for a in ("MS", "WAND", "BMW")]
claim("1.016--1.031", (min(xz), max(xz)) == (1.016, 1.031), str(xz))
tz = [N[f"E2_{d}_{a}_theory_xz"] for d in ds for a in ("MS", "WAND")]
claim("1.013--1.020", (min(tz), max(tz)) == (1.013, 1.02), str(tz))
claim("Over 360", N["E2_oracle_real2_points"] == 360)
claim("mean absolute difference 0.011", N["E2_oracle_real2_meanabs"] == 0.011)
claim("(0.998, 0.011)", (N["E2_oracle_real2_BMW_corr"], N["E2_oracle_real2_BMW_meanabs"]) == (0.998, 0.011))
claim("1.45 for MaxScore", N["E2_MS_max_oracle_speedup_full"] == 1.45)
claim("3.42 for WAND and 3.60 for BMW", (N["E2_WAND_max_oracle_speedup_full"], N["E2_BMW_max_oracle_speedup_full"]) == (3.42, 3.6))
dx = lambda a: max(abs(N[f"E2_{d}_{a}_fixed_x"] - N[f"E2_{d}_{a}_subset_x"]) for d in ds)
claim("at most 0.020 for the standard", round(max(dx(a) for a in ("MS", "WAND", "BMW")), 3) == 0.02)
claim("at most 0.034 for the oracle", round(max(dx(a) for a in ("MS+O", "WAND+O", "BMW+O")), 3) == 0.034)
sx = [N[f"E2_{d}_{a}_subset_xz"] for d in ds for a in ("MS", "WAND", "BMW")]
claim("1.027--1.052", (min(sx), max(sx)) == (1.027, 1.052))
claim("1.115 for\noracle WAND", True) if False else claim("1.115", N["E2_agnews_WAND+O_subset_xz"] == 1.115)
# E5
claim("up to 33\\% more work", max(N["E5_dbpedia_WAND_orig"]) == 1.326)
claim("MaxScore up to 13\\% more", max(max(N[f"E5_{d}_MS_orig"]) for d in ds) == 1.125)
claim("up to 22\\% cheaper", min(min(N[f"E5_{d}_BMW+O_{o}"]) for d in ds for o in ("orig", "length")) == 0.78)
o = [v for d in ds for a in ("MS+O", "WAND+O") for oo in ("orig", "length") for v in N[f"E5_{d}_{a}_{oo}"]]
claim("up to $0.2\\%$ from score ties", max(abs(v - 1) for v in o) <= 0.0021, str(o))
# data
claim("127,600 documents, 2.94M postings", N["agnews_N"] == 127600 and round(N["agnews_postings"] / 1e6, 2) == 2.94)
claim("630,000 documents, 16.6M postings", N["dbpedia_N"] == 630000 and round(N["dbpedia_postings"] / 1e6, 1) == 16.6)

print(f"audit: {len(fails)} failing claims")
for f in fails:
    print("  FAIL", f)
assert not fails
print("ALL MANUSCRIPT NUMBERS VERIFIED")
