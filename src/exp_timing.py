"""E6: wall-clock timing study (fixed index statistics, statsmode 2).

Each algorithm is run 7 times per query and the median traversal time is kept (index and impacts in
memory; impact computation is excluded from the timed region). Jobs run one at a time, single-threaded,
so that timings are not disturbed by a concurrent process. Raw rows: results/E6_timing.tsv
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from exp_real import SUBSETS, KS, HDR

ENGINE = os.path.join(ROOT, "src", "engine")
REPS = 7


def main(datasets=("agnews", "dbpedia")):
    outdir = os.path.join(ROOT, "results", "tmp_E6"); os.makedirs(outdir, exist_ok=True)
    outs = []
    for ds in datasets:
        for d in SUBSETS[ds]:
            for k in KS:
                out = os.path.join(outdir, f"{ds}_{d}_{k}.tsv")
                if not (os.path.exists(out) and os.path.getsize(out) > 0):
                    tmp = out + ".part"
                    subprocess.run([ENGINE, "real", os.path.join(ROOT, "data", "processed", ds, "index.bin"),
                                    os.path.join(ROOT, "data", "processed", ds, "queries.txt"), str(d), str(k), "2", tmp,
                                    "64", str(REPS)], check=True)
                    with open(tmp) as f, open(out, "w") as g:
                        for line in f:
                            g.write(ds + "\t" + line)
                    os.remove(tmp)
                outs.append(out)
                print("done", ds, d, k, flush=True)
    with open(os.path.join(ROOT, "results", "E6_timing.tsv"), "w") as g:
        g.write(HDR)
        for o in outs:
            g.write(open(o).read())


if __name__ == "__main__":
    main()
