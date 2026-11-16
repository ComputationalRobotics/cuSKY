/* cuSKY scope timers (stage 1: where BRISK's "other" time and the CPU-retained phases go).
 * CUSKY_PROF_SCOPE("name") at the top of a function body times every call of it, whatever the return path
 * (GCC's cleanup attribute). Times are inclusive (nested scopes are counted in both) and wall-clock; a call
 * made inside an OpenMP parallel region is counted separately (its time is per thread, not wall time).
 * The table is printed to stdout at exit (lines "cuSKY profile: ...", sorted by time). */
#ifndef CUSKY_PROF_H
#define CUSKY_PROF_H
typedef struct { int id; int par; double t0; } CuskyPT;
int cusky_prof_id(const char *name);
CuskyPT cusky_prof_begin(int id);
void cusky_prof_end(CuskyPT *p);
#define CUSKY_PROF_SCOPE(NAME) \
    static int cusky_pid_ = -1; if (cusky_pid_ < 0) cusky_pid_ = cusky_prof_id(NAME); \
    CuskyPT cusky_pt_ __attribute__((cleanup(cusky_prof_end))) = cusky_prof_begin(cusky_pid_)
/* stage 4 measurement: a timer per size class of a dense kernel (n < 256, < 1024, < 4096, >= 4096), active only with
 * CUSKY_PROF_DENSE=1 (otherwise a flag test and no lock) */
int cusky_prof_dense_on(void);
static inline int cusky_prof_cls(long s) { return s < 256 ? 0 : s < 1024 ? 1 : s < 4096 ? 2 : 3; }
#define CUSKY_PROF_SIZED(NAME, SIZE) \
    static int cusky_pids_[4] = { -1, -1, -1, -1 }; \
    const int cusky_on_ = cusky_prof_dense_on(); const int cusky_c_ = cusky_on_ ? cusky_prof_cls(SIZE) : 0; \
    if (cusky_on_ && cusky_pids_[cusky_c_] < 0) { \
        static const char *const cusky_nm_[4] = { NAME " n<256", NAME " n<1024", NAME " n<4096", NAME " n>=4096" }; \
        cusky_pids_[cusky_c_] = cusky_prof_id(cusky_nm_[cusky_c_]); } \
    CuskyPT cusky_pt_ __attribute__((cleanup(cusky_prof_end))) = cusky_prof_begin(cusky_on_ ? cusky_pids_[cusky_c_] : -1)
#endif
