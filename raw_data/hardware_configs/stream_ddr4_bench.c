#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <omp.h>
#include <windows.h>
#include <immintrin.h>

static double now_sec(void) {
    static LARGE_INTEGER freq = {0};
    LARGE_INTEGER t;
    if (!freq.QuadPart) QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t);
    return (double)t.QuadPart / (double)freq.QuadPart;
}

int main(void) {
    // 512 MB per array (>14x L3 cache of 35 MB on Xeon E5-2697 v3)
    size_t N = 64ULL * 1024 * 1024;
    double *a = (double*)_aligned_malloc(N * sizeof(double), 64);
    double *b = (double*)_aligned_malloc(N * sizeof(double), 64);
    double *c = (double*)_aligned_malloc(N * sizeof(double), 64);
    if (!a || !b || !c) {
        printf("ALLOC FAILED\n");
        return 1;
    }

    #pragma omp parallel for
    for (long long i = 0; i < (long long)N; i++) {
        a[i] = 1.0 + (double)(i & 7) * 0.001;
        b[i] = 2.0;
        c[i] = 0.0;
    }

    // Measure live AVX2 all-core clock via tight FMA loop (2 dependent ops/cycle -> known IPC)
    // Better: measure wall time of 400M dependent FMA chains (Haswell FMA latency = 5 cycles)
    {
        int nt_clk[] = {1, 8, 10, 12, 14};
        printf("=== LIVE AVX2 EFFECTIVE CLOCK PROBE (Haswell FMA latency=5 cyc) ===\n");
        for (int ci = 0; ci < 5; ci++) {
            int nt = nt_clk[ci];
            omp_set_num_threads(nt);
            double sum_ghz = 0.0;
            double t0 = now_sec();
            #pragma omp parallel reduction(+:sum_ghz)
            {
                __m256d v0 = _mm256_set1_pd(1.0000001);
                __m256d v1 = _mm256_set1_pd(1.00000001);
                __m256d v2 = _mm256_set1_pd(0.00000001);
                // 200M dependent FMAs = 1,000,000,000 cycles on Haswell (latency=5)
                for (long long k = 0; k < 200000000LL; k++) {
                    v0 = _mm256_fmadd_pd(v0, v1, v2);
                }
                double tmp[4];
                _mm256_storeu_pd(tmp, v0);
                sum_ghz += (tmp[0] > 0.0 ? 1.0 : 0.0);
            }
            double dt = now_sec() - t0;
            double est_ghz = 1.0 / dt; // 1.0e9 cycles / dt / 1e9 = 1/dt GHz
            printf("Threads=%2d | 1G-cyc dt=%.4fs | Est AVX2 All-Core Clock = %.2f GHz (chk=%.0f)\n", nt, dt, est_ghz, sum_ghz);
        }
    }

    printf("\n=== TRUE AVX2 DDR4 STREAM BANDWIDTH (512 MB/array, >14x L3) ===\n");
    int threads_list[] = {1, 4, 8, 10, 12, 14};
    for (int ti = 0; ti < 6; ti++) {
        int nt = threads_list[ti];
        omp_set_num_threads(nt);

        // Warmup
        #pragma omp parallel for
        for (long long i = 0; i < (long long)N; i++) c[i] = a[i];

        // Read-only (pure weight streaming like LLM TG!)
        double total_s = 0.0;
        double t0 = now_sec();
        for (int r = 0; r < 8; r++) {
            double s = 0.0;
            #pragma omp parallel for reduction(+:s)
            for (long long i = 0; i < (long long)N; i++) s += a[i];
            total_s += s;
        }
        double dt_read = now_sec() - t0;
        double bw_read = (8.0 * (double)N * sizeof(double) / 1e9) / dt_read;

        // Copy (Read+Write)
        t0 = now_sec();
        for (int r = 0; r < 5; r++) {
            #pragma omp parallel for
            for (long long i = 0; i < (long long)N; i++) c[i] = a[i];
        }
        double dt_copy = now_sec() - t0;
        double bw_copy = (5.0 * 2.0 * (double)N * sizeof(double) / 1e9) / dt_copy;

        // Triad (2 Reads + 1 Write)
        t0 = now_sec();
        for (int r = 0; r < 5; r++) {
            #pragma omp parallel for
            for (long long i = 0; i < (long long)N; i++) c[i] = a[i] + 3.0 * b[i];
        }
        double dt_triad = now_sec() - t0;
        double bw_triad = (5.0 * 3.0 * (double)N * sizeof(double) / 1e9) / dt_triad;

        printf("T=%2d | Read=%.2f GB/s | Copy=%.2f GB/s | Triad=%.2f GB/s | chk=%.0f\n",
               nt, bw_read, bw_copy, bw_triad, total_s > 0 ? 1.0 : 0.0);
    }

    _aligned_free(a);
    _aligned_free(b);
    _aligned_free(c);
    return 0;
}
