"""E1: synthetic term-independence model -- engine counts vs Theorem 3 / Corollary 5.
Writes results/E1_synth.tsv (raw engine rows, one per replicate x algorithm) with a config column.
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "src", "engine")
CONFIGS = {
    "SA": ([0.05, 0.02, 0.01], [1.0, 2.0, 3.0]),
    "SB": ([0.1, 0.03, 0.01, 0.003], [2.3, 3.5, 4.6, 5.8]),
    "SC": ([0.2, 0.08, 0.03, 0.01, 0.004], [1.61, 2.53, 3.51, 4.61, 5.52]),
    "SD": ([0.05, 0.01], [3.0, 4.6]),
}
NS = [10_000, 31_623, 100_000, 316_228, 1_000_000, 3_162_278, 10_000_000]
KS = [10, 100, 1000]


def reps_for(N, quick):
    r = 100 if N <= 100_000 else 40 if N <= 1_000_000 else 12 if N <= 3_200_000 else 6
    return max(2, r // 10) if quick else r


def job(args):
    cfg, N, k, quick = args
    p, U = CONFIGS[cfg]
    out = os.path.join(ROOT, "results", "tmp_E1", f"{cfg}_{N}_{k}.tsv")
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return out
    seed = 1000 + NS.index(N) * 10 + KS.index(k) + 100 * list(CONFIGS).index(cfg)
    tmp = out + ".part"
    if os.path.exists(tmp):
        os.remove(tmp)
    subprocess.run([ENGINE, "synth", str(N), str(k), str(len(p)), str(reps_for(N, quick)), str(seed), tmp]
                   + [str(x) for x in p] + [str(x) for x in U] + ["2.0", "64"], check=True)
    with open(tmp) as f, open(out, "w") as g:
        for line in f:
            g.write(cfg + "\t" + line)
    os.remove(tmp)
    return out


def main(quick=False):
    os.makedirs(os.path.join(ROOT, "results", "tmp_E1"), exist_ok=True)
    jobs = [(c, N, k, quick) for c in CONFIGS for N in NS for k in KS if k * 10 <= N]
    jobs.sort(key=lambda j: -j[1])
    with ThreadPoolExecutor(2) as ex:
        outs = list(ex.map(job, jobs))
    with open(os.path.join(ROOT, "results", "E1_synth.tsv"), "w") as g:
        g.write("cfg\ttag\trep\tell\tN\tk\talg\tevals\tpostings\tconsidered\tseeks\tbprobes\ttime_ns\tsk\tsafe\n")
        for o in sorted(outs):
            g.write(open(o).read())
    print("E1 done", len(outs))


if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
