"""Monte Carlo checks of docs/theory.md that do not use the C engine.

T3  Theorem 3 (Beta representation): i.i.d. documents from the term-independence model; the
    expected WAND / MaxScore work from theory.expected_cost agrees with direct simulation.
T4  Theorem 4 (oracle-elasticity identity) for a FIXED finite corpus in uniformly random order
    (exchangeable, not i.i.d.): E C*(N) = N [E C(N) - E C(N-1)], where C(N-1) is the work on the
    first N-1 documents of the permutation.  E C* is deterministic for a fixed corpus; the right side
    is estimated over many random permutations.
T5  Lemma 1 consequence used by Theorem 4: per-document pathwise equality c(D_j, theta0) =
    c(D_j, Theta^{(-j)}), with Theta^{(-j)} the k-th largest score among the other documents.
T6  Theorem 6(a): no algorithm satisfying the safety property does fewer than the k(1 + H_N - H_k)
    expected heap entries; exhaustive heap-entry counts match that formula.
"""
import heapq, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import theory


def sample_docs(rng, n, p, U, gamma=2.0):
    X = rng.random((n, len(p))) < p
    W = U * rng.random((n, len(p))) ** gamma
    return (X * W).sum(1), (X * U).sum(1), X


def wand_cost(S, UB, k):
    h = []; c = 0
    for s, ub in zip(S, UB):
        if ub == 0:
            continue
        th = h[0] if len(h) == k else -np.inf
        c += ub > th
        if len(h) < k:
            heapq.heappush(h, s)
        elif s > h[0]:
            heapq.heapreplace(h, s)
    return c


def test_T3(rng):
    p, U = np.array([0.08, 0.03, 0.01]), np.array([1.2, 2.5, 3.7])
    N, k, R = 20000, 10, 400
    sims = [wand_cost(*sample_docs(rng, N, p, U)[:2], k) for _ in range(R)]
    pop = theory.model_population(p, U, seed=1)
    th = theory.expected_cost(pop, "WAND", N, k, nodes=2000)
    m, se = np.mean(sims), np.std(sims) / np.sqrt(R)
    print(f"T3 WAND  theory {th:.1f}  sim {m:.1f} +- {1.96 * se:.1f}")
    assert abs(m - th) < 3.5 * se + 0.005 * th


def test_T4_T5(rng):
    p, U = np.array([0.2, 0.1, 0.05]), np.array([1.0, 1.7, 2.9])
    N, k, R = 3000, 5, 6000
    S, UB, _ = sample_docs(rng, N, p, U)          # one fixed corpus
    s_k = np.sort(S)[-k]
    th0 = s_k - 1e-12
    Cstar = int(np.sum(UB > th0))
    # T5: pathwise per-document equality
    order = np.argsort(-S)
    for j in range(N):
        others = np.delete(S, j)
        th_minus = np.partition(others, -k)[-k]
        assert (UB[j] > th0) == (UB[j] > th_minus) or S[j] > th_minus
        if S[j] > th_minus:                      # top-k document: both must evaluate (safety)
            assert UB[j] > th0 and UB[j] > th_minus
    # T4: N [E C(N) - E C(N-1)] over random permutations (difference = cost of the last document)
    last = []
    for _ in range(R):
        perm = rng.permutation(N)
        j = perm[-1]
        th = np.partition(S[perm[:-1]], -k)[-k]
        last.append(UB[j] > th)
    rhs = N * np.mean(last); se = N * np.std(last) / np.sqrt(R)
    print(f"T4 E C* = {Cstar}  vs  N*E[last-doc work] = {rhs:.1f} +- {1.96 * se:.1f}")
    assert abs(rhs - Cstar) < 3.5 * se + 1e-9


def test_T6(rng):
    N, k, R = 5000, 20, 300
    cnt = []
    for _ in range(R):
        S = rng.random(N); h = []; c = 0
        for s in S:
            if len(h) < k:
                heapq.heappush(h, s); c += 1
            elif s > h[0]:
                heapq.heapreplace(h, s); c += 1
        cnt.append(c)
    H = lambda n: np.sum(1.0 / np.arange(1, n + 1))
    exact = k * (1 + H(N) - H(k))
    m, se = np.mean(cnt), np.std(cnt) / np.sqrt(R)
    print(f"T6 heap entries {m:.1f} +- {1.96 * se:.1f}  vs k(1+H_N-H_k) = {exact:.1f}")
    assert abs(m - exact) < 3.5 * se


if __name__ == "__main__":
    rng = np.random.default_rng(2026)
    test_T3(rng); test_T4_T5(rng); test_T6(rng)
    print("ALL THEORY TESTS PASSED")
