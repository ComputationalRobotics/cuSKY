// Run as a fresh process with CUSKY_DENSE=1, CUSKY_DENSE_MINN=1 and CUSKY_DN_COLDFLOPS=0.
#include "cusky_dn.h"
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <vector>

int main() {
    int count = 0;
    if (cudaGetDeviceCount(&count) != cudaSuccess || !count) return 1;
    const char *selection = std::getenv("CUSKY_DEVICE");
    const int target = selection ? std::atoi(selection) : 0;
    if (target < 0 || target >= count || cudaSetDevice((target + 1) % count) != cudaSuccess) return 1;
    for (int n : {129, 300}) {
        const int ld = n + 3;
        std::vector<double> a(ld * n, 0.0), c(ld * n);
        for (int j = 0; j < n; ++j) a[j * ld + j] = 1.0;
        for (double beta : {1.0, 0.0}) {
            const double upper = beta == 1.0 ? 13.0 : 77.0;
            for (int j = 0; j < n; ++j)
                for (int i = 0; i < ld; ++i)
                    c[j * ld + i] = i >= n ? -5.0 : (i < j ? upper : 0.0);
            if (!cusky_dn_syrk("L", "N", n, n, 1.0, a.data(), ld, beta, c.data(), ld)) return 1;
            int actual = -1;
            if (cudaGetDevice(&actual) != cudaSuccess || actual != target) return 1;
            for (int j = 0; j < n; ++j) {
                for (int i = 0; i < ld; ++i) {
                    const double expected = i >= n ? -5.0 : (i < j ? upper : (i == j ? 1.0 : 0.0));
                    if (c[j * ld + i] != expected) {
                        std::fprintf(stderr, "n=%d beta=%g C(%d,%d)=%g, expected %g\n", n, beta, i, j, c[j * ld + i], expected);
                        return 1;
                    }
                }
            }
        }
    }
    std::printf("dense lower triangle, padding and device %d of %d: PASS\n", target, count);
    return 0;
}
