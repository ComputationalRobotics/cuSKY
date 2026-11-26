// Sparse Schur assembly over local PSD blocks. A work group owns a global
// constraint column, including every stage that contributes to that column.
#include <cuda_runtime.h>
#include <algorithm>
#include <climits>
#include <memory>
#include <new>
#include <vector>
#include "cusky_stage_asm.h"
#include "cusky_gpu.h"

namespace {
struct Stage {
    int n, cols, first;
    size_t matrix, rows;
};
struct Column {
    CliqueEnt target;
    int entry, end;
};
struct Visit { int stage, col; };
struct Entry { int row, col; double value; };

template<class T> struct DeviceArray {
    T *p = nullptr;
    ~DeviceArray() { cudaFree(p); }
    bool allocate(size_t n) {
        return n && n <= SIZE_MAX / sizeof(T) && cudaMalloc(&p, n * sizeof(T)) == cudaSuccess;
    }
    bool upload(const std::vector<T>& v) {
        return allocate(v.size()) && cudaMemcpy(p, v.data(), v.size()*sizeof(T), cudaMemcpyHostToDevice) == cudaSuccess;
    }
};

__global__ void assemble_columns(const Stage *stages, const Column *columns, const Entry *entries,
                                 const int *row_index, const int *ptr, const Visit *visits,
                                 const double *states, double *out) {
    const int owner = blockIdx.x;
    for (int v = ptr[owner]; v < ptr[owner+1]; ++v) {
        const Visit visit = visits[v];
        const Stage s = stages[visit.stage];
        const Column a = columns[s.first + visit.col];
        const double *x = states + s.matrix, *zi = x + s.n*s.n;
        for (int j = visit.col + threadIdx.x; j < s.cols; j += blockDim.x) {
            const Column b = columns[s.first+j];
            double sum = 0;
            for (int f = b.entry; f < b.end; ++f) {
                const Entry right = entries[f];
                double term = 0;
                for (int e = a.entry; e < a.end; ++e) {
                    const Entry left = entries[e];
                    term += left.value * x[left.col*s.n + right.row] * zi[left.row*s.n + right.col];
                }
                sum += right.value * term;
            }
            const bool a_first = a.target.pl <= b.target.pl;
            const CliqueEnt target = a_first ? a.target : b.target;
            const int r = a_first ? j : visit.col;
            const int row = row_index[s.rows + (size_t)target.sl*s.cols + r];
            out[target.cb + row] += sum;
        }
        // Two stages can share an entry and assign it to different lanes.
        __syncthreads();
    }
}
}

struct CuskyStageAsm {
    int device = 0, m = 0, calls = 0;
    size_t panels = 0;
    std::vector<size_t> offsets, lengths;
    std::vector<double> states;
    DeviceArray<Stage> stages;
    DeviceArray<Column> columns;
    DeviceArray<Visit> visits;
    DeviceArray<Entry> entries;
    DeviceArray<int> ptr, rows;
    DeviceArray<double> scaling, output;
};

static bool eligible(const Block& b) {
    return b.type == BLK_SDP && b.n > 0 && b.n <= 256 && b.ns > 0 && b.ns == b.ncon &&
           !b.nd && !b.cls && !b.dict && !b.lowrank && b.foff && b.ffr && b.ffc && b.ffv;
}

extern "C" CuskyStageAsm *cusky_stage_create(const Problem *p, SChol *factor, CliqueTab **tables) {
    if (!cusky_gpu_enabled()) return nullptr;
    try {
        std::unique_ptr<CuskyStageAsm> plan(new CuskyStageAsm);
        plan->m = p->m;
        plan->panels = schol_pansz(factor);
        size_t pairs = 0;
        for (int k = 0; k < p->nblk; ++k) if (eligible(p->blk[k])) {
            const size_t n = p->blk[k].ns;
            pairs += n*(n+1)/2;
        }
        if (!pairs) return nullptr;
        const char *dev = getenv("CUSKY_DEVICE");
        plan->device = dev ? atoi(dev) : 0;
        if (cudaSetDevice(plan->device) != cudaSuccess || !plan->output.allocate(plan->panels)) {
            cudaGetLastError(); return nullptr;
        }
        std::vector<Stage> stages;
        std::vector<Column> columns;
        std::vector<Entry> entries;
        std::vector<int> rows, owners, ptr((size_t)p->m+1);
        plan->offsets.resize(p->nblk); plan->lengths.resize(p->nblk);
        size_t scalars = 0;
        for (int k = 0; k < p->nblk; ++k) {
            const Block& b = p->blk[k];
            if (!eligible(b)) continue;
            std::unique_ptr<CliqueTab, decltype(&clique_tab_free)> temporary(nullptr, clique_tab_free);
            const CliqueTab *t = tables ? tables[k] : nullptr;
            if (!t) { temporary.reset(schol_clique_table(factor, b.ncon, b.con)); t = temporary.get(); }
            if (!t) continue;
            // ss pairs must have the same orientation in every participating block.
            for (int j = 0; j < b.ns; ++j)
                if (b.slist[j] != j || (j && b.con[j] <= b.con[j-1])) return nullptr;
            if (columns.size() + b.ns >= INT_MAX || entries.size()+b.foff[b.ns] >= INT_MAX) return nullptr;
            stages.push_back({b.n, b.ns, (int)columns.size(), scalars, rows.size()});
            rows.insert(rows.end(), t->rp, t->rp + (size_t)t->nslot*b.ns);
            plan->offsets[k] = scalars;
            plan->lengths[k] = (size_t)b.n*b.n;
            scalars += 2*plan->lengths[k];
            const int base = (int)entries.size();
            for (int j = 0; j < b.ns; ++j) {
                columns.push_back({t->e[j], base+b.foff[j], base+b.foff[j+1]});
                owners.push_back(b.con[j]);
                ++ptr[b.con[j]+1];
            }
            for (int e = 0; e < b.foff[b.ns]; ++e) entries.push_back({b.ffr[e], b.ffc[e], b.ffv[e]});
        }
        if (stages.empty()) return nullptr;
        for (int i = 0; i < p->m; ++i) ptr[i+1] += ptr[i];
        std::vector<int> next(ptr);
        std::vector<Visit> visits(columns.size());
        for (int k = 0; k < (int)stages.size(); ++k)
            for (int j = 0; j < stages[k].cols; ++j)
                visits[next[owners[stages[k].first+j]]++] = {k,j};
        plan->states.resize(scalars);
        if (!plan->stages.upload(stages) || !plan->entries.upload(entries) || !plan->columns.upload(columns) ||
            !plan->rows.upload(rows) || !plan->visits.upload(visits) || !plan->ptr.upload(ptr) ||
            !plan->scaling.allocate(scalars)) { cudaGetLastError(); return nullptr; }
        if (getenv("CUSKY_VERBOSE")) printf("cuSKY stage assembly: %zu local PSD blocks, %zu column visits\n",stages.size(),visits.size());
        return plan.release();
    } catch (const std::bad_alloc&) { return nullptr; }
}

extern "C" int cusky_stage_covers(const CuskyStageAsm *p, int block) { return p->lengths[block] != 0; }

extern "C" int cusky_stage_run(CuskyStageAsm *p, const double **x, const double **zi, double *panels) {
    if (cudaSetDevice(p->device) != cudaSuccess) return 0;
    for (size_t k = 0; k < p->lengths.size(); ++k) {
        const size_t n = p->lengths[k];
        if (!n) continue;
        double *state = p->states.data()+p->offsets[k];
        memcpy(state, x[k], n*sizeof(double)); memcpy(state+n, zi[k], n*sizeof(double));
    }
    const size_t bytes = p->panels*sizeof(double);
    if (cudaMemcpy(p->scaling.p, p->states.data(), p->states.size()*sizeof(double), cudaMemcpyHostToDevice) != cudaSuccess ||
        cudaMemset(p->output.p, 0, bytes) != cudaSuccess) return 0;
    assemble_columns<<<p->m,128>>>(p->stages.p, p->columns.p, p->entries.p, p->rows.p, p->ptr.p,
                                     p->visits.p, p->scaling.p, p->output.p);
    if (cudaGetLastError() != cudaSuccess || cudaMemcpy(panels,p->output.p,bytes,cudaMemcpyDeviceToHost) != cudaSuccess) return 0;
    ++p->calls;
    return 1;
}

extern "C" void cusky_stage_destroy(CuskyStageAsm *p) {
    if (!p) return;
    if (getenv("CUSKY_VERBOSE")) printf("cuSKY stage assembly: %d sparse assemblies on GPU\n",p->calls);
    cudaSetDevice(p->device); delete p; cudaGetLastError();
}
