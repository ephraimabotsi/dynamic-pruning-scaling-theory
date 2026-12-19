/* engine.c -- document-at-a-time (DAAT) top-k engines with exact work counters.
 *
 * Algorithms (all rank-safe):
 *   0 EXH   exhaustive disjunctive DAAT (RankedOR)
 *   1 MS    MaxScore (Turtle & Flood 1995; essential/non-essential DAAT form)
 *   2 WAND  Weak-AND (Broder et al. 2003)
 *   3 BMW   Block-Max WAND (Ding & Suel 2011), fixed blocks of B postings
 * Each of 1-3 is run twice: with the usual threshold (theta starts at -inf) and with an
 * oracle initial threshold equal to (just below) the true k-th score ("+O" variants).
 *
 * Modes
 *   real  <index.bin> <queries.txt> <d> <k> <statsmode>
 *         statsmode 0: idf/avgdl from the full collection, term bounds U_t from the subset
 *                   1: idf/avgdl and U_t from the subset (each subset indexed on its own)
 *                   2: idf/avgdl and U_t from the full collection (fixed index statistics)
 *         <out.tsv> [B=64] [reps=1]   (reps > 1: each algorithm is run reps times and the
 *         median traversal time is reported; work counters are identical across repetitions)
 *         queries.txt lines: qid ell t1 .. tell   (term ids)
 *         Only documents with docid < d participate (docids are randomly permuted, so this
 *         is a uniformly random nested subset).  BM25 with k1=0.9, b=0.4.
 *   synth <N> <k> <ell> <reps> <seed> <out.tsv> <p_1..p_ell> <U_1..U_ell> [gamma=2] [B=64]
 *         i.i.d. documents; term t present w.p. p_t; impact U_t * V^gamma, V~U(0,1).
 *
 * Output: one line per (query or replicate, algorithm):
 *   tag qid ell d k alg evals postings considered seeks blockprobes time_ns sk safe
 * evals      : documents fully scored (EXH/WAND/BMW) or opened (MS: docs with an essential term)
 * postings   : posting impacts added into a score accumulator
 * considered : MS: documents opened; WAND/BMW: pivots examined
 * seeks      : nextGEQ calls
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct {
    int32_t *doc; double *imp; int64_t len; double U;
    int64_t nb; int32_t *blast; double *bmax; /* blocks */
    int64_t pos; int64_t blk;                  /* cursor state */
} List;

static int64_t NDOC;      /* sentinel docid = d */
static int B = 64;
static int REPS = 1;   /* timing repetitions per algorithm (real mode, optional 9th argument; max 63) */
static long long c_evals, c_post, c_cons, c_seek, c_bprobe;

static inline int32_t cur(List *L) { return L->pos < L->len ? L->doc[L->pos] : (int32_t)NDOC; }
static inline void nxt(List *L) { L->pos++; }
static void seek(List *L, int32_t t) {          /* galloping nextGEQ */
    c_seek++;
    if (L->pos >= L->len || L->doc[L->pos] >= t) return;
    int64_t lo = L->pos, step = 1, hi;
    while (1) { hi = lo + step; if (hi >= L->len || L->doc[hi] >= t) break; lo = hi; step <<= 1; }
    if (hi > L->len) hi = L->len;
    /* doc[lo] < t, answer in (lo, hi] */
    while (hi - lo > 1) { int64_t m = (lo + hi) / 2; if (L->doc[m] >= t) hi = m; else lo = m; }
    L->pos = hi;
}
static double blockmax_at(List *L, int32_t t, int32_t *last) {   /* block containing first posting >= t */
    c_bprobe++;
    if (L->blk < L->pos / B) L->blk = L->pos / B;
    while (L->blk < L->nb && L->blast[L->blk] < t) L->blk++;
    if (L->blk >= L->nb) { *last = (int32_t)NDOC; return 0.0; }
    *last = L->blast[L->blk];
    return L->bmax[L->blk];
}
static void reset(List *Ls, int n) { for (int i = 0; i < n; i++) { Ls[i].pos = 0; Ls[i].blk = 0; } }

/* ---- top-k min-heap ---- */
static double *H; static int32_t *HD; static int hn, K; static double TH0;
static inline double thr(void) { double h = (hn == K) ? H[0] : -INFINITY; return h > TH0 ? h : TH0; }
static void hpush(double s, int32_t d) {
    if (hn < K) {
        int i = hn++; H[i] = s; HD[i] = d;
        while (i > 0) { int p = (i - 1) / 2; if (H[p] <= H[i]) break;
            double t = H[p]; H[p] = H[i]; H[i] = t; int32_t u = HD[p]; HD[p] = HD[i]; HD[i] = u; i = p; }
    } else {
        H[0] = s; HD[0] = d; int i = 0;
        while (1) { int l = 2 * i + 1, r = l + 1, m = i;
            if (l < hn && H[l] < H[m]) m = l; if (r < hn && H[r] < H[m]) m = r;
            if (m == i) break; double t = H[m]; H[m] = H[i]; H[i] = t; int32_t u = HD[m]; HD[m] = HD[i]; HD[i] = u; i = m; }
    }
}
static inline void offer(double s, int32_t d) { if (s > thr()) hpush(s, d); }

/* ---- algorithms ---- */
static void run_exh(List *Ls, int n) {
    while (1) {
        int32_t c = (int32_t)NDOC;
        for (int i = 0; i < n; i++) { int32_t x = cur(&Ls[i]); if (x < c) c = x; }
        if (c >= NDOC) break;
        double s = 0; c_evals++;
        for (int i = 0; i < n; i++) if (cur(&Ls[i]) == c) { s += Ls[i].imp[Ls[i].pos]; c_post++; nxt(&Ls[i]); }
        offer(s, c);
    }
}
static int cmpU(const void *a, const void *b) {
    double x = (*(List *const *)a)->U, y = (*(List *const *)b)->U; return (x > y) - (x < y);
}
static void run_ms(List *Ls, int n) {
    List *o[64]; double P[65];
    for (int i = 0; i < n; i++) o[i] = &Ls[i];
    qsort(o, n, sizeof(List *), cmpU);
    P[0] = 0; for (int i = 0; i < n; i++) P[i + 1] = P[i] + o[i]->U;
    int e = 0; while (e < n && P[e + 1] <= thr()) e++;
    while (e < n) {
        int32_t c = (int32_t)NDOC;
        for (int j = e; j < n; j++) { int32_t x = cur(o[j]); if (x < c) c = x; }
        if (c >= NDOC) break;
        c_cons++; c_evals++;
        double s = 0;
        for (int j = e; j < n; j++) if (cur(o[j]) == c) { s += o[j]->imp[o[j]->pos]; c_post++; nxt(o[j]); }
        for (int j = e - 1; j >= 0; j--) {
            if (s + P[j + 1] <= thr()) break;
            seek(o[j], c);
            if (cur(o[j]) == c) { s += o[j]->imp[o[j]->pos]; c_post++; }
        }
        if (s > thr()) { hpush(s, c); while (e < n && P[e + 1] <= thr()) e++; }
    }
}
static void sort_by_doc(List **o, int n) {
    for (int i = 1; i < n; i++) { List *x = o[i]; int32_t dx = cur(x); int j = i - 1;
        while (j >= 0 && cur(o[j]) > dx) { o[j + 1] = o[j]; j--; } o[j + 1] = x; }
}
static void run_wand(List *Ls, int n, int bmw) {
    List *o[64]; for (int i = 0; i < n; i++) o[i] = &Ls[i];
    while (1) {
        sort_by_doc(o, n);
        double acc = 0; int p = -1;
        for (int i = 0; i < n; i++) { if (cur(o[i]) >= NDOC) break; acc += o[i]->U; if (acc > thr()) { p = i; break; } }
        if (p < 0) break;
        int32_t pv = cur(o[p]);
        c_cons++;
        while (p + 1 < n && cur(o[p + 1]) == pv) p++;
        int doeval = 1;
        if (bmw) {
            double bub = 0; int32_t mlast = (int32_t)NDOC, l;
            for (int i = 0; i <= p; i++) { bub += blockmax_at(o[i], pv, &l); if (l < mlast) mlast = l; }
            if (bub <= thr()) {
                int64_t nx = (int64_t)mlast + 1;
                if (p + 1 < n && cur(o[p + 1]) < nx) nx = cur(o[p + 1]);
                if (nx <= pv) nx = pv + 1;
                int best = 0; for (int i = 1; i <= p; i++) if (o[i]->U > o[best]->U) best = i;
                seek(o[best], (int32_t)(nx < NDOC ? nx : NDOC));
                doeval = 0;
            }
        }
        if (!doeval) continue;
        if (cur(o[0]) == pv) {
            double s = 0; c_evals++;
            for (int i = 0; i < n; i++) if (cur(o[i]) == pv) { s += o[i]->imp[o[i]->pos]; c_post++; nxt(o[i]); }
            offer(s, pv);
        } else {
            int best = -1;
            for (int i = 0; i < p; i++) if (cur(o[i]) < pv && (best < 0 || o[i]->U > o[best]->U)) best = i;
            seek(o[best], pv);
        }
    }
}

static double now_ns(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e9 + t.tv_nsec; }
static int cmpd(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return (x < y) - (x > y); }

static void build_blocks(List *L) {
    L->nb = (L->len + B - 1) / B;
    L->blast = malloc(sizeof(int32_t) * (L->nb + 1)); L->bmax = malloc(sizeof(double) * (L->nb + 1));
    for (int64_t b = 0; b < L->nb; b++) {
        int64_t e = (b + 1) * B; if (e > L->len) e = L->len;
        double m = 0; for (int64_t i = b * B; i < e; i++) if (L->imp[i] > m) m = L->imp[i];
        L->bmax[b] = m; L->blast[b] = L->doc[e - 1];
    }
    double U = 0; for (int64_t i = 0; i < L->len; i++) if (L->imp[i] > U) U = L->imp[i];
    L->U = U;
}

static const char *ANAME[] = {"EXH", "MS", "WAND", "BMW", "MS+O", "WAND+O", "BMW+O"};

/* run all algorithms on one query; returns 1 if all safe */
static void run_all(FILE *out, const char *tag, long qid, int n, List *Ls, int64_t d, int k) {
    double *ref = malloc(sizeof(double) * k); int nref;
    double sk = -INFINITY;
    for (int a = 0; a < 7; a++) {
        int alg = a < 4 ? a : a - 3;
        double tms[64];
        for (int r = 0; r < REPS; r++) {   /* repeated runs: identical work, median time reported */
            reset(Ls, n); hn = 0; K = k;
            TH0 = -INFINITY;
            if (a >= 4) TH0 = (nref == k) ? sk - 1e-9 * fabs(sk) - 1e-12 : -INFINITY;
            c_evals = c_post = c_cons = c_seek = c_bprobe = 0;
            double ta = now_ns();
            if (alg == 0) run_exh(Ls, n); else if (alg == 1) run_ms(Ls, n); else run_wand(Ls, n, alg == 3);
            tms[r] = now_ns() - ta;
        }
        for (int i = 1; i < REPS; i++) { double v = tms[i]; int j = i - 1; while (j >= 0 && tms[j] > v) { tms[j + 1] = tms[j]; j--; } tms[j + 1] = v; }
        double t0 = 0, t1 = tms[REPS / 2];
        double *got = malloc(sizeof(double) * (hn + 1)); for (int i = 0; i < hn; i++) got[i] = H[i];
        qsort(got, hn, sizeof(double), cmpd);
        int safe = 1;
        if (a == 0) { nref = hn; memcpy(ref, got, sizeof(double) * hn); if (hn == k) sk = got[k - 1]; }
        else {
            if (hn != nref) safe = 0;
            else for (int i = 0; i < hn; i++) if (fabs(got[i] - ref[i]) > 1e-9 * (1 + fabs(ref[i]))) { safe = 0; break; }
        }
        fprintf(out, "%s\t%ld\t%d\t%lld\t%d\t%s\t%lld\t%lld\t%lld\t%lld\t%lld\t%.0f\t%.9g\t%d\n", tag, qid, n,
                (long long)d, k, ANAME[a], c_evals, c_post, c_cons, c_seek, c_bprobe, t1 - t0, sk, safe);
        if (!safe) fprintf(stderr, "UNSAFE %s q=%ld alg=%s\n", tag, qid, ANAME[a]);
        free(got);
    }
    free(ref);
}

/* ------------------------------------------------------------------ real mode */
static int mode_real(int argc, char **argv) {
    if (argc < 8) { fprintf(stderr, "usage: real index queries d k statsmode out [B]\n"); return 1; }
    FILE *f = fopen(argv[2], "rb"); if (!f) { perror("index"); return 1; }
    int64_t hdr[3]; if (fread(hdr, 8, 3, f) != 3) return 1;
    int64_t N = hdr[0], V = hdr[1], P = hdr[2];
    int32_t *dl = malloc(4 * N); int64_t *offs = malloc(8 * (V + 1));
    int32_t *pd = malloc(4 * P); int32_t *ptf = malloc(4 * P);
    if (fread(dl, 4, N, f) != (size_t)N || fread(offs, 8, V + 1, f) != (size_t)(V + 1) ||
        fread(pd, 4, P, f) != (size_t)P || fread(ptf, 4, P, f) != (size_t)P) { fprintf(stderr, "short read\n"); return 1; }
    fclose(f);
    int64_t d = atoll(argv[4]); int k = atoi(argv[5]); int sm = atoi(argv[6]);
    if (argc > 8) B = atoi(argv[8]);
    if (argc > 9) { REPS = atoi(argv[9]); if (REPS < 1) REPS = 1; if (REPS > 63) REPS = 63; }
    if (d > N) d = N; NDOC = d;
    double k1 = 0.9, b = 0.4;
    int64_t Nst = (sm == 1) ? d : N; double sumdl = 0; for (int64_t i = 0; i < Nst; i++) sumdl += dl[i];
    double avgdl = sumdl / Nst;
    H = malloc(sizeof(double) * (k + 1)); HD = malloc(sizeof(int32_t) * (k + 1));
    FILE *q = fopen(argv[3], "r"); FILE *out = fopen(argv[7], "w");
    long qid; int n;
    while (fscanf(q, "%ld %d", &qid, &n) == 2) {
        List Ls[64]; int m = 0;
        for (int i = 0; i < n; i++) {
            long t; if (fscanf(q, "%ld", &t) != 1) return 1;
            int64_t s = offs[t], e = offs[t + 1];
            /* prefix of postings with docid < d */
            int64_t lo = s, hi = e; while (lo < hi) { int64_t mid = (lo + hi) / 2; if (pd[mid] < d) lo = mid + 1; else hi = mid; }
            int64_t len = lo - s;
            int64_t dfst = (sm == 1) ? len : (e - s);
            if (len == 0) continue;
            double idf = log(1.0 + ((double)Nst - dfst + 0.5) / (dfst + 0.5));
            List *L = &Ls[m++]; L->len = len; L->doc = pd + s; L->imp = malloc(sizeof(double) * len);
            for (int64_t j = 0; j < len; j++) { double tf = ptf[s + j], dd = dl[pd[s + j]];
                L->imp[j] = idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dd / avgdl)); }
            build_blocks(L);
            if (sm == 2) {          /* bound over the full posting list */
                double U = L->U;
                for (int64_t j = len; j < e - s; j++) { double tf = ptf[s + j], dd = dl[pd[s + j]];
                    double w = idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dd / avgdl)); if (w > U) U = w; }
                L->U = U;
            }
        }
        if (m > 0) { char tag[64]; snprintf(tag, sizeof tag, "real%d", sm); run_all(out, tag, qid, m, Ls, d, k); }
        for (int i = 0; i < m; i++) { free(Ls[i].imp); free(Ls[i].blast); free(Ls[i].bmax); }
    }
    fclose(out); fclose(q);
    return 0;
}

/* ------------------------------------------------------------------ synthetic mode */
static uint64_t rs;
static inline uint64_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
static inline double urand(void) { return ((rnd() >> 11) + 0.5) * (1.0 / 9007199254740992.0); }

static int mode_synth(int argc, char **argv) {
    if (argc < 8) { fprintf(stderr, "usage: synth N k ell reps seed out p.. U.. [gamma] [B]\n"); return 1; }
    int64_t N = atoll(argv[2]); int k = atoi(argv[3]); int n = atoi(argv[4]); int reps = atoi(argv[5]);
    uint64_t seed = strtoull(argv[6], 0, 10);
    FILE *out = fopen(argv[7], "a");
    double p[64], U[64]; for (int i = 0; i < n; i++) { p[i] = atof(argv[8 + i]); U[i] = atof(argv[8 + n + i]); }
    double gam = argc > 8 + 2 * n ? atof(argv[8 + 2 * n]) : 2.0;
    if (argc > 9 + 2 * n) B = atoi(argv[9 + 2 * n]);
    NDOC = N;
    H = malloc(sizeof(double) * (k + 1)); HD = malloc(sizeof(int32_t) * (k + 1));
    for (int r = 0; r < reps; r++) {
        rs = seed * 0x9E3779B97F4A7C15ULL + (uint64_t)r * 0xBF58476D1CE4E5B9ULL + 12345; for (int w = 0; w < 10; w++) rnd();
        List Ls[64];
        for (int i = 0; i < n; i++) {
            int64_t cap = (int64_t)(N * p[i] + 10 * sqrt(N * p[i] + 1) + 16);
            List *L = &Ls[i]; L->doc = malloc(4 * cap); L->imp = malloc(8 * cap); L->len = 0;
            double lq = log1p(-p[i]);
            int64_t x = -1;
            while (1) { /* geometric gaps */
                int64_t g = (p[i] >= 1.0) ? 1 : 1 + (int64_t)floor(log(urand()) / lq);
                x += g; if (x >= N) break;
                if (L->len >= cap) { cap *= 2; L->doc = realloc(L->doc, 4 * cap); L->imp = realloc(L->imp, 8 * cap); }
                L->doc[L->len] = (int32_t)x; L->imp[L->len] = U[i] * pow(urand(), gam); L->len++;
            }
            build_blocks(L);
            L->U = U[i];   /* use the model upper bound, as an index would store a fixed bound */
        }
        char tag[32]; snprintf(tag, sizeof tag, "synth");
        run_all(out, tag, (long)(seed * 100000 + r), n, Ls, N, k);
        for (int i = 0; i < n; i++) { free(Ls[i].doc); free(Ls[i].imp); free(Ls[i].blast); free(Ls[i].bmax); }
    }
    fclose(out);
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "modes: real | synth\n"); return 1; }
    if (!strcmp(argv[1], "real")) return mode_real(argc, argv);
    if (!strcmp(argv[1], "synth")) return mode_synth(argc, argv);
    fprintf(stderr, "unknown mode\n"); return 1;
}
