"""Verification of src/engine.c.

T1  rank safety: every pruning algorithm returns the exhaustive top-k scores (all queries).
T2  exact characterisation (Lemma 1 + Prop. 2 of docs/theory.md): with Theta_{i-1} the
    k-th best score among documents 0..i-1 (identical for every safe algorithm),
      EXH evaluates  #{i : doc i contains a query term}
      WAND evaluates #{i : UB(i) > Theta_{i-1}}             UB(i) = sum of U_t over terms in i
      MS opens       #{i : doc i contains an essential term for Theta_{i-1}}
    and the "+O" variants satisfy the same identities with max(Theta_{i-1}, theta0).
    Checked document-by-document by an independent Python re-implementation.
"""
import os, subprocess, sys, tempfile
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "src", "engine")


def write_index(path, docs, V):
    N = len(docs)
    dl = np.array([sum(c for _, c in d) for d in docs], np.int32)
    post = [[] for _ in range(V)]
    for i, d in enumerate(docs):
        for t, c in d:
            post[t].append((i, c))
    offs = np.zeros(V + 1, np.int64)
    for t in range(V):
        offs[t + 1] = offs[t] + len(post[t])
    pd = np.array([x for t in range(V) for x, _ in post[t]], np.int32)
    ptf = np.array([c for t in range(V) for _, c in post[t]], np.int32)
    with open(path, "wb") as f:
        np.array([N, V, len(pd)], np.int64).tofile(f); dl.tofile(f); offs.tofile(f); pd.tofile(f); ptf.tofile(f)
    return dl, post


def run(rng, N=3000, V=40, nq=60, k=10, d=None):
    zipf = 1.0 / np.arange(1, V + 1) ** 0.9; zipf /= zipf.sum()
    docs = []
    for _ in range(N):
        L = rng.integers(3, 25)
        ts, cs = np.unique(rng.choice(V, size=L, p=zipf), return_counts=True)
        docs.append(list(zip(ts.tolist(), cs.tolist())))
    tmp = tempfile.mkdtemp()
    ip, qp, op = (os.path.join(tmp, x) for x in ("i.bin", "q.txt", "o.tsv"))
    dl, post = write_index(ip, docs, V)
    qs = []
    with open(qp, "w") as f:
        for q in range(nq):
            ell = int(rng.integers(2, 6)); t = rng.choice(V, size=ell, replace=False)
            qs.append(t); f.write(f"{q} {ell} " + " ".join(map(str, t)) + "\n")
    d = d or N
    subprocess.run([ENGINE, "real", ip, qp, str(d), str(k), "0", op], check=True)
    rows = [l.rstrip("\n").split("\t") for l in open(op)]
    res = {(int(r[1]), r[5]): r for r in rows}
    k1, b = 0.9, 0.4; avgdl = dl.mean()
    nbad = 0; nchk = 0
    for q, terms in enumerate(qs):
        lists = []
        for t in terms:
            P = [(i, c) for i, c in post[t] if i < d]
            if not P:
                continue
            df = len(post[t]); idf = np.log(1 + (N - df + 0.5) / (df + 0.5))
            imp = {i: idf * c * (k1 + 1) / (c + k1 * (1 - b + b * dl[i] / avgdl)) for i, c in P}
            lists.append(imp)
        if not lists:
            continue
        U = [max(m.values()) for m in lists]
        order = np.argsort(U, kind="stable")
        Pre = np.concatenate([[0], np.cumsum(np.array(U)[order])])
        alldocs = sorted(set().union(*[m.keys() for m in lists]))
        # exhaustive theta trajectory
        heap = []; theta_before = {}
        import heapq
        for i in alldocs:
            theta_before[i] = heap[0] if len(heap) == k else -np.inf
            s = sum(m.get(i, 0.0) for m in lists)
            if len(heap) < k:
                heapq.heappush(heap, s)
            elif s > heap[0]:
                heapq.heapreplace(heap, s)
        sk = sorted(heap)[0] if len(heap) == k else -np.inf
        th0 = sk - 1e-9 * abs(sk) - 1e-12 if len(heap) == k else -np.inf

        def pred(alg, oracle):
            c = 0
            for i in alldocs:
                th = max(theta_before[i], th0) if oracle else theta_before[i]
                if alg == "WAND":
                    ub = sum(U[j] for j, m in enumerate(lists) if i in m)
                    c += ub > th
                else:
                    e = 0
                    while e < len(lists) and Pre[e + 1] <= th:
                        e += 1
                    ess = set(order[e:].tolist())
                    c += any(i in lists[j] for j in ess)
            return c
        checks = {"EXH": len(alldocs), "WAND": pred("WAND", 0), "MS": pred("MS", 0),
                  "WAND+O": pred("WAND", 1), "MS+O": pred("MS", 1)}
        for alg, v in checks.items():
            got = int(res[(q, alg)][6]); nchk += 1
            if got != v:
                nbad += 1; print("MISMATCH", q, alg, got, v)
        for alg in ("MS", "WAND", "BMW", "MS+O", "WAND+O", "BMW+O"):
            assert res[(q, alg)][13] == "1", ("unsafe", q, alg)
    return nchk, nbad


def main():
    rng = np.random.default_rng(1)
    tot = bad = 0
    for trial in range(6):
        k = [1, 5, 10, 50, 10, 3][trial]
        d = [None, None, 1700, None, 999, None][trial]
        c, b = run(rng, k=k, d=d)
        tot += c; bad += b
    print(f"T1 safety: all pruning runs safe; T2 exact characterisation: {tot - bad}/{tot} counts match")
    assert bad == 0
    print("ALL ENGINE TESTS PASSED")


if __name__ == "__main__":
    main()
