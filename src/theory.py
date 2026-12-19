"""Exact and asymptotic cost formulas for threshold-driven DAAT top-k processing
(docs/theory.md, Theorems 3-6).

A population is described by
   S      : score of every document in the population (0 for non-matching documents)
   pass(t): fraction of the population an algorithm works on when the threshold is t
Then, for a random document order and N documents,
   E C(N,k)  = k*pi0 + sum_{i=k+1}^{N} E[ pi( theta(V_i) ) ],  V_i ~ Beta(k, i-k)      (Thm 3)
   E C*(N,k) = k + (N-k) E[ (pi(theta(V)) - A(theta(V))) / (1 - A(theta(V))) ],  V~Beta(k,N-k+1) (Cor 5)
where theta(v) is the population score at upper-tail fraction v and A(t) the fraction scoring > t.
"""
import numpy as np
from scipy import stats

NQ = 256                                  # quantile nodes for Beta expectations
QN = (np.arange(NQ) + 0.5) / NQ


class Population:
    """(Weighted) population of document scores plus per-algorithm pass functions.
    S: scores; w: probability weights (default uniform); ub: WAND upper bound per row;
    ms_groups: (P, g) prefix sums of sorted U and pass fraction g_e for e non-essential lists."""

    def __init__(self, S, w=None, ub=None, ms_groups=None, match=None):
        S = np.asarray(S, float)
        self.M = len(S)
        w = np.full(self.M, 1.0 / self.M) if w is None else np.asarray(w, float) / np.sum(w)
        o = np.argsort(-S, kind="stable")
        self.Sdesc, self.cw = S[o], np.cumsum(w[o])           # tail weight up to and incl. row
        oa = np.argsort(S, kind="stable")
        self.Sasc, self.cwa = S[oa], np.cumsum(w[oa])
        if ub is not None:
            ou = np.argsort(ub, kind="stable")
            self.ub_sorted, self.cwu = np.asarray(ub, float)[ou], np.cumsum(w[ou])
        self.match = float(w[S > 0].sum()) if match is None else match
        self.ms = ms_groups

    def theta(self, v):
        j = np.searchsorted(self.cw, np.asarray(v, float) - 1e-15, side="left")
        return self.Sdesc[np.clip(j, 0, self.M - 1)]

    @staticmethod
    def _tail(sorted_vals, cum, t):                         # weight of values > t
        j = np.searchsorted(sorted_vals, t, side="right")
        below = np.where(j > 0, cum[np.maximum(j - 1, 0)], 0.0)
        return np.clip(cum[-1] - below, 0.0, 1.0)

    def above(self, t):
        return self._tail(self.Sasc, self.cwa, t)

    def pi(self, alg, t):
        t = np.asarray(t, float)
        if alg == "EXH":
            return np.full_like(t, self.match)
        if alg == "WAND":
            return self._tail(self.ub_sorted, self.cwu, t)
        if alg == "MS":
            P, g = self.ms
            e = np.searchsorted(P[1:], t, side="right")
            return g[e]
        raise ValueError(alg)


from functools import lru_cache


@lru_cache(maxsize=4096)
def _beta_nodes(a, b):
    """Quantile nodes of Beta(a,b) for a tuple of (a,b) pairs (cached)."""
    a = np.array(a, float)[:, None]; b = np.array(b, float)[:, None]
    return stats.beta.ppf(QN[None, :], a, b)


def _beta_expect(fun, a, b):
    """E[fun(V)] for V~Beta(a,b), arrays a,b broadcast; midpoint quantile rule."""
    a = tuple(np.atleast_1d(a).astype(float).tolist()); b = tuple(np.atleast_1d(b).astype(float).tolist())
    if len(a) == 1 and len(b) > 1:
        a = a * len(b)
    return fun(_beta_nodes(a, b)).mean(axis=1)


def expected_cost(pop, alg, N, k, nodes=300):
    """Theorem 3: exact expected work (up to quadrature) for N docs in random order."""
    N = int(N); k = int(k)
    if N <= k:
        return N * pop.match
    f = lambda v: pop.pi(alg, pop.theta(v))
    i_exact = np.arange(k + 1, min(N, 4 * k + 50) + 1)
    tot = k * pop.match + _beta_expect(f, np.full(len(i_exact), k), i_exact - k).sum()
    lo = i_exact[-1]
    if N > lo:
        grid = np.unique(np.round(np.geomspace(lo, N, nodes)).astype(np.int64))
        vals = _beta_expect(f, np.full(len(grid), k), grid - k)
        # sum_{i=lo+1}^{N} f(i) ~ trapezoid in i (f is smooth and monotone in i)
        tot += np.trapezoid(vals, grid) + 0.5 * (vals[-1] - vals[0])
    return float(tot)


def expected_cost_oracle(pop, alg, N, k):
    """Corollary 5: exact expected work with the initial threshold set to the final k-th score.
    If fewer than k documents match, no threshold exists and every matching document is
    processed; that event is {V >= match} for V~Beta(k, N-k+1) and contributes E[M; M<k] with
    M ~ Binomial(N, match)."""
    N = int(N); k = int(k)
    if N <= k:
        return N * pop.match
    def f(v):
        t = pop.theta(v); A = pop.above(t); p = pop.pi(alg, t)
        val = k + (N - k) * np.where(A < 1, (p - A) / np.maximum(1 - A, 1e-300), 0.0)
        return np.where(v < pop.match, val, 0.0)
    main = _beta_expect(f, np.array([k]), np.array([N - k + 1]))[0]
    m = np.arange(0, k)
    few = float((m * stats.binom.pmf(m, N, pop.match)).sum())
    return float(main + few)


def marginal(pop, alg, N, k):
    """E[pi(Theta_{N})]: expected work on the (N+1)-th document (dC/dN)."""
    f = lambda v: pop.pi(alg, pop.theta(v))
    return float(_beta_expect(f, np.array([k]), np.array([max(N + 1 - k, 1)]))[0])


def elasticities(pop, alg, N, k, h=0.05):
    """Local exponents x = dlnC/dlnN and z = dlnC/dlnk (central differences)."""
    c = lambda n, kk: np.log(expected_cost(pop, alg, n, kk))
    x = (c(N * np.exp(h), k) - c(N * np.exp(-h), k)) / (2 * h)
    kp, km = max(1, round(k * np.exp(h))), max(1, round(k * np.exp(-h)))
    z = (c(N, kp) - c(N, km)) / (np.log(kp) - np.log(km)) if kp != km else np.nan
    return x, z


# ---------------------------------------------------------------- model populations
def model_population(p, U, gamma=2.0, m=200_000, seed=0):
    """Term-independence model of the synthetic engine (term t present w.p. p_t, impact
    U_t u^gamma).  Stratified over the 2^ell presence patterns: every non-empty pattern gets m
    conditional samples and its exact probability as weight, so rare high-scoring patterns
    (which decide the top-k tail) are resolved as well as common ones."""
    rng = np.random.default_rng(seed)
    p = np.asarray(p, float); U = np.asarray(U, float); n = len(p)
    Ss, ws, ubs, pats = [np.zeros(1)], [np.array([np.prod(1 - p)])], [np.zeros(1)], [np.zeros((1, n), bool)]
    for code in range(1, 2 ** n):
        pat = np.array([(code >> t) & 1 for t in range(n)], bool)
        prob = np.prod(np.where(pat, p, 1 - p))
        W = U[pat] * rng.random((m, pat.sum())) ** gamma
        Ss.append(W.sum(1)); ws.append(np.full(m, prob / m)); ubs.append(np.full(m, U[pat].sum()))
        pats.append(np.broadcast_to(pat, (m, n)))
    S, w, ub, X = np.concatenate(Ss), np.concatenate(ws), np.concatenate(ubs), np.concatenate(pats)
    order = np.argsort(U, kind="stable")
    P = np.concatenate([[0], np.cumsum(U[order])])
    g = np.array([w[X[:, order[e:]].any(1)].sum() for e in range(n)] + [0.0])
    return Population(S, w=w, ub=ub, ms_groups=(P, g), match=float(1 - np.prod(1 - p)))


def ms_pass_from_lists(U, member):
    """member: (M, n) boolean membership matrix; returns (P, g) for MaxScore."""
    U = np.asarray(U, float); n = len(U)
    order = np.argsort(U, kind="stable")
    P = np.concatenate([[0], np.cumsum(U[order])])
    g = np.array([member[:, order[e:]].any(1).mean() for e in range(n)] + [0.0])
    return P, g


if __name__ == "__main__":
    pop = model_population([0.05, 0.02, 0.01], [1, 2, 3])
    for alg in ("EXH", "MS", "WAND"):
        print(alg, [round(expected_cost(pop, alg, 200000, 10), 1)], "oracle", round(expected_cost_oracle(pop, alg, 200000, 10), 1))
