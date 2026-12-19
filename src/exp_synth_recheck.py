"""E1b: every E1 cell whose simulated mean fell outside its 95% CI around the theory value is
re-simulated with 10x the replicates and fresh seeds (decision rule fixed before re-running).
Heavy-tailed cost distributions (rare thresholds falling below a bound-sum step) make the sample
CI of a small replicate set unreliable; the re-run tests whether the gap persists.
"""
import os, subprocess, sys
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import theory
from exp_synth import CONFIGS, reps_for, ENGINE


def job(cell):
    cfg, N, k = cell
    p, U = CONFIGS[cfg]
    out = os.path.join(ROOT, "results", "tmp_E1b", f"{cfg}_{N}_{k}.tsv")
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return out
    tmp = out + ".part"
    if os.path.exists(tmp):
        os.remove(tmp)
    reps = 10 * reps_for(N, False)
    subprocess.run([ENGINE, "synth", str(N), str(k), str(len(p)), str(reps), str(900000 + hash((cfg, N, k)) % 100000), tmp]
                   + [str(x) for x in p] + [str(x) for x in U] + ["2.0", "64"], check=True)
    with open(tmp) as f, open(out, "w") as g:
        for line in f:
            g.write(cfg + "\t" + line)
    os.remove(tmp)
    return out


def main():
    os.makedirs(os.path.join(ROOT, "results", "tmp_E1b"), exist_ok=True)
    T = pd.read_csv(os.path.join(ROOT, "results", "E1_theory_vs_sim.csv"))
    flagged = T[~T.inside]
    cells = sorted(set(zip(flagged.cfg, flagged.N, flagged.k)), key=lambda c: -c[1])
    with ThreadPoolExecutor(2) as ex:
        outs = list(ex.map(job, cells))
    cols = "cfg\ttag\trep\tell\tN\tk\talg\tevals\tpostings\tconsidered\tseeks\tbprobes\ttime_ns\tsk\tsafe".split("\t")
    D = pd.concat([pd.read_csv(o, sep="\t", header=None, names=cols) for o in outs])
    assert D.safe.min() == 1
    g = D.groupby(["cfg", "N", "k", "alg"]).evals.agg(["mean", "std", "count"]).reset_index()
    pops = {c: theory.model_population(*CONFIGS[c], seed=0) for c in CONFIGS}
    rows = []
    for _, f in flagged.iterrows():
        r = g[(g.cfg == f.cfg) & (g.N == f.N) & (g.k == f.k) & (g.alg == f.alg)].iloc[0]
        ci = 1.96 * r["std"] / np.sqrt(r["count"])
        rows.append(dict(cfg=f.cfg, N=f.N, k=f.k, alg=f.alg, theory=f.theory, sim_E1=f.sim, n_E1=f.n,
                         sim_E1b=r["mean"], ci95_E1b=ci, n_E1b=r["count"],
                         rel_err_E1b=(r["mean"] - f.theory) / f.theory, inside_E1b=abs(r["mean"] - f.theory) <= ci))
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(ROOT, "results", "E1b_recheck.csv"), index=False)
    print(f"flagged cells: {len(R)}; inside 95% CI after 10x replicates: {R.inside_E1b.sum()}/{len(R)};"
          f" max |rel err| E1b: {100 * R.rel_err_E1b.abs().max():.2f}%")
    print(R.sort_values("rel_err_E1b").round(4).to_string())


if __name__ == "__main__":
    main()
