"""E2/E5: real collections (AG News, DBpedia) with BM25 (k1=0.9, b=0.4).

E2: nested random subsets d (docid prefix of the randomly permuted index), k in {10,100,1000},
    term statistics either from the full collection (stats=0, the setting of the theory) or from
    the subset (stats=1, the setting of Gallagher et al. 2025).
E5: full collections in three docid orders (random / original file order / longest-first).
Raw rows: results/E2_real.tsv and results/E5_order.tsv
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "src", "engine")
SUBSETS = {"agnews": [10_000, 20_000, 40_000, 80_000, 127_600],
           "dbpedia": [10_000, 20_000, 40_000, 80_000, 160_000, 320_000, 630_000]}
KS = [10, 100, 1000]
HDR = "dataset\ttag\tqid\tell\td\tk\talg\tevals\tpostings\tconsidered\tseeks\tbprobes\ttime_ns\tsk\tsafe\n"


def run(index_name, query_name, d, k, sm, outdir):
    out = os.path.join(outdir, f"{index_name}_{d}_{k}_{sm}.tsv")
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return out
    tmp = out + ".part"
    pidx = os.path.join(ROOT, "data", "processed", index_name, "index.bin")
    q = os.path.join(ROOT, "data", "processed", query_name, "queries.txt")
    subprocess.run([ENGINE, "real", pidx, q, str(d), str(k), str(sm), tmp, "64"], check=True)
    with open(tmp) as f, open(out, "w") as g:
        for line in f:
            g.write(index_name + "\t" + line)
    os.remove(tmp)
    return out


def collect(outs, path):
    with open(path, "w") as g:
        g.write(HDR)
        for o in sorted(outs):
            g.write(open(o).read())


def main():
    d2 = os.path.join(ROOT, "results", "tmp_E2"); os.makedirs(d2, exist_ok=True)
    jobs = [(ds, ds, d, k, sm, d2) for ds in SUBSETS for d in SUBSETS[ds] for k in KS for sm in (0, 1, 2)]
    with ThreadPoolExecutor(2) as ex:
        outs = list(ex.map(lambda a: run(*a), jobs))
    collect(outs, os.path.join(ROOT, "results", "E2_real.tsv"))
    d5 = os.path.join(ROOT, "results", "tmp_E5"); os.makedirs(d5, exist_ok=True)
    jobs = [(f"{ds}{suf}", ds, SUBSETS[ds][-1], k, 2, d5) for ds in SUBSETS for suf in ("", "_orig", "_length") for k in KS]
    with ThreadPoolExecutor(2) as ex:
        outs = list(ex.map(lambda a: run(*a), jobs))
    collect(outs, os.path.join(ROOT, "results", "E5_order.tsv"))
    print("E2/E5 done")


if __name__ == "__main__":
    main()
