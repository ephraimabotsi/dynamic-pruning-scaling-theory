"""Generate query sets following Gallagher, Mackenzie & Moffat (SIGIR-AP 2025, Sec. 3):
each query of length ell is formed by choosing a random document from the smallest subset
(docids < D0) and sampling ell distinct non-stopword terms from it, so that every query has
at least one conjunctive match in every nested subset.
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(name, nq=400, ells=(2, 3, 4, 5), D0=10000, seed=7):
    pdir = os.path.join(ROOT, "data", "processed", name)
    src = json.load(open(os.path.join(pdir, "query_sources.json")))
    rng = np.random.default_rng(seed + sum(map(ord, name)))
    out = os.path.join(pdir, "queries.txt")
    qid = 0
    with open(out, "w") as f:
        for ell in ells:
            made = 0
            while made < nq:
                d = int(rng.integers(0, D0))
                terms = src[str(d)]
                if len(terms) < ell:
                    continue
                t = rng.choice(terms, size=ell, replace=False)
                f.write(f"{qid} {ell} " + " ".join(str(int(x)) for x in t) + "\n")
                qid += 1; made += 1
    print(out, qid)


if __name__ == "__main__":
    main(sys.argv[1])
