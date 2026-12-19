/* fa_sim.c -- reproduces the probabilistic cost law of Fagin's Algorithm (FA) cited in
 * Fagin, Lotem & Naor (JCSS 2003, Sec. 3): with m independently ordered lists over N objects,
 * FA's sorted-access depth is Theta(N^{(m-1)/m} k^{1/m}).  Also records the depth at which the
 * Threshold Algorithm (TA, Sec. 4) halts for the sum aggregate on i.i.d. U(0,1) grades.
 * usage: fa_sim N m k reps seed   -> lines: N m k rep FA_depth TA_depth
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint64_t rs;
static inline uint64_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
static inline double ur(void) { return ((rnd() >> 11) + 0.5) * (1.0 / 9007199254740992.0); }
static double *G; static int M;
static int cmpk; static int cmpdesc(const void *a, const void *b) {
    double x = G[(size_t)(*(const int *)a) * M + cmpk], y = G[(size_t)(*(const int *)b) * M + cmpk];
    return (x < y) - (x > y);
}
/* min-heap of k doubles */
static double *hp; static int hn, K;
static void push(double s) {
    if (hn < K) { int i = hn++; hp[i] = s; while (i) { int p = (i - 1) / 2; if (hp[p] <= hp[i]) break; double t = hp[p]; hp[p] = hp[i]; hp[i] = t; i = p; } }
    else if (s > hp[0]) { hp[0] = s; int i = 0; while (1) { int l = 2 * i + 1, r = l + 1, m = i;
        if (l < hn && hp[l] < hp[m]) m = l;
        if (r < hn && hp[r] < hp[m]) m = r;
        if (m == i) break;
        double t = hp[m]; hp[m] = hp[i]; hp[i] = t; i = m; } }
}
int main(int argc, char **argv) {
    if (argc < 6) { fprintf(stderr, "usage: fa_sim N m k reps seed\n"); return 1; }
    int N = atoi(argv[1]); M = atoi(argv[2]); K = atoi(argv[3]); int reps = atoi(argv[4]); uint64_t seed = strtoull(argv[5], 0, 10);
    G = malloc(sizeof(double) * (size_t)N * M);
    int **L = malloc(sizeof(int *) * M); for (int j = 0; j < M; j++) L[j] = malloc(sizeof(int) * N);
    unsigned char *seen = malloc(N); char *done = malloc(N); hp = malloc(sizeof(double) * (K + 1));
    for (int r = 0; r < reps; r++) {
        rs = seed * 0x9E3779B97F4A7C15ULL + r * 7919ULL + 99; for (int w = 0; w < 8; w++) rnd();
        for (size_t i = 0; i < (size_t)N * M; i++) G[i] = ur();
        for (int j = 0; j < M; j++) { for (int i = 0; i < N; i++) L[j][i] = i; cmpk = j; qsort(L[j], N, sizeof(int), cmpdesc); }
        /* FA */
        memset(seen, 0, N); int full = 0, fa = -1;
        for (int t = 0; t < N && fa < 0; t++)
            for (int j = 0; j < M; j++) { int o = L[j][t]; if (++seen[o] == M) { if (++full >= K) { fa = t + 1; break; } } }
        /* TA, sum aggregate */
        memset(done, 0, N); hn = 0; int ta = N;
        for (int t = 0; t < N; t++) {
            double tau = 0;
            for (int j = 0; j < M; j++) { int o = L[j][t]; tau += G[(size_t)o * M + j];
                if (!done[o]) { done[o] = 1; double s = 0; for (int q = 0; q < M; q++) s += G[(size_t)o * M + q]; push(s); } }
            if (hn == K && hp[0] >= tau) { ta = t + 1; break; }
        }
        printf("%d\t%d\t%d\t%d\t%d\t%d\n", N, M, K, r, fa, ta);
    }
    return 0;
}
