#!/bin/bash
# cuSKY build: presolve and direct primal–dual IPM with the GPU Schur backend.
# Run on a compute node (Sapphire Rapids: -march=native as BRISK's Makefile); never on the login node.
#   bash tools/prepare_sources.sh                                  (once: brisk/ = BRISK 1.6.5 + cuSKY's hooks)
#   BUILD_TAG=<tag> srun -p test -c 16 --mem=16G -t 00:30:00 bash build.sh [cusky|test|all]
# Outputs: bin/cusky, bin/test_backend; logs in build/logs/. Objects in build/<variant>-src
# (copies of the sources: the pristine tree stays read-only). Each build recompiles the solver objects.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")" && pwd)
WHAT=${1:-cusky}
TAG=${BUILD_TAG:-b2}                      # build directory suffix (a new tag = a clean build; nothing is deleted)
# Site settings (defaults: FASRC's Cannon cluster). CUSKY_MODULES="" skips loading modules (gcc and nvcc already on
# PATH); CUSKY_GCC_CHECK=0 accepts a gcc other than 12.2.0; OPENBLAS_LIB is the directory holding libopenblas.so.0.
CUSKY_MODULES=${CUSKY_MODULES-gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01}
if [ -n "$CUSKY_MODULES" ]; then
    source /etc/profile.d/lmod.sh 2>/dev/null || source /etc/profile.d/modules.sh 2>/dev/null || true
    module load $CUSKY_MODULES >/dev/null 2>&1
fi
[ "${CUSKY_GCC_CHECK:-1}" = 0 ] || gcc --version | head -1 | grep -q ' 12\.2\.0' || { echo "gcc 12.2.0 not found: $(gcc --version | head -1) (CUSKY_GCC_CHECK=0 accepts it)"; exit 4; }
command -v nvcc >/dev/null || { echo "nvcc not found"; exit 4; }
CUDA_HOME=${CUDA_HOME:-$(dirname $(dirname $(command -v nvcc)))}
OB=${OPENBLAS_LIB:-$HOME/cuadmm-env/lib}      # OpenBLAS 0.3.34 (pthreads), as in the CPU campaign
[ -e "$OB/libopenblas.so.0" ] || { echo "libopenblas.so.0 not found in $OB (set OPENBLAS_LIB)"; exit 4; }
CF="-O3 -march=native -funroll-loops -ffp-contract=off -fopenmp -std=gnu11 -Wall -Wextra -Wno-unused-parameter"
BLAS="-L$OB -Wl,-rpath,$OB -l:libopenblas.so.0 -ldl"
mkdir -p $ROOT/bin $ROOT/build/logs
exec 9>"$ROOT/build/$TAG.lock"
flock -x 9
LOG=$ROOT/build/logs
{ echo "=== $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?} what=$WHAT"; gcc --version | head -1; nvcc --version | tail -2;
  lscpu | grep -E 'Model name'; } >> $LOG/build_env.txt

build_variant() {   # $1 name, $2 source dir, $3 extra compiler flags (through CC), $4 extra link
    # BRISK's Makefile is used as it is: CFLAGS is NOT overridden (a command-line CFLAGS would drop the
    # Makefile's per-target additions, e.g. -frounding-math for boundcert.o); extra defines ride on CC.
    local name=$1 src=$2 xcf=$3 xld=$4 B=$ROOT/build/$1-src-$TAG
    mkdir -p $B
    cp -a $src/. $B/                       # (new or changed files only matter to make; nothing is deleted)
    chmod -R u+w $B
    cd $B
    # glibc 2.28: sparsechol.c needs _GNU_SOURCE for RTLD_DEFAULT (main.c and solver.c define it themselves)
    gcc $xcf $CF -DHAVE_AMD -DNDEBUG -D_GNU_SOURCE -c -o sparsechol.o sparsechol.c
    # prepare_sources and archived checkouts preserve timestamps. Force a
    # rebuild so a restored .c or .inc can never reuse an older object.
    # sparsechol.o was compiled above with its required feature macros.
    make -B --old-file=sparsechol.o -j${SLURM_CPUS_ON_NODE:-8} CC="gcc $xcf" BLASLIB="$BLAS $xld" brisk > $LOG/make_$name.txt 2>&1 || { tail -30 $LOG/make_$name.txt; exit 5; }
    local destination temporary
    for destination in "$ROOT/bin/$name-$TAG" "$ROOT/bin/$name"; do
        temporary=$(mktemp "$destination.XXXXXX")
        cp -p brisk "$temporary"
        mv -f "$temporary" "$destination"
    done
    echo "$name-$TAG: $(sha256sum $ROOT/bin/$name-$TAG | cut -d' ' -f1)  $(date -Is) (build dir $B)" >> $LOG/build_env.txt
}

case "$WHAT" in cusky|test|all) ;; *) echo "usage: bash build.sh [cusky|test|all]" >&2; exit 2;; esac
if [ "$WHAT" = cusky ] || [ "$WHAT" = all ]; then
    B=$ROOT/build/cusky-src-$TAG; mkdir -p $B
    cp -p $ROOT/gpu/cusky_gpu.h $ROOT/gpu/cusky_prof.h $ROOT/gpu/cusky_asm.h $B/
    gcc -O2 -fopenmp -std=gnu11 -Wall -c $ROOT/gpu/cusky_prof.c -o $B/cusky_prof.o
    # -fmad=false: the scalings round as BRISK's host code does (no contraction into FMAs)
    nvcc -O3 -std=c++17 -gencode arch=compute_80,code=sm_80 -gencode arch=compute_90,code=sm_90 -fmad=false -Xcompiler -fPIC -I$ROOT/gpu -c $ROOT/gpu/cusky_dense.cu -o $B/cusky_dense.o > $LOG/nvcc_cusky.txt 2>&1 || { cat $LOG/nvcc_cusky.txt; exit 6; }
    nvcc -O3 -std=c++17 -gencode arch=compute_80,code=sm_80 -gencode arch=compute_90,code=sm_90 -fmad=false -Xcompiler -fPIC,-fopenmp -I$ROOT/gpu -c $ROOT/gpu/cusky_asm.cu -o $B/cusky_asm.o >> $LOG/nvcc_cusky.txt 2>&1 || { cat $LOG/nvcc_cusky.txt; exit 6; }
    nvcc -O3 -std=c++17 -gencode arch=compute_80,code=sm_80 -gencode arch=compute_90,code=sm_90 -fmad=false -Xcompiler -fPIC,-fopenmp -I$ROOT/gpu -c $ROOT/gpu/cusky_dn.cu -o $B/cusky_dn.o >> $LOG/nvcc_cusky.txt 2>&1 || { cat $LOG/nvcc_cusky.txt; exit 6; }
    cp -p $ROOT/gpu/cusky_dn.h $B/
    # 2026-11-23 (build d10): the structured Direct IPM (tools/apply_struct_hooks.py; off unless CUSKY_STRUCT / CUSKY_SPGPU)
    nvcc -O3 -std=c++17 -gencode arch=compute_80,code=sm_80 -gencode arch=compute_90,code=sm_90 -fmad=false -Xcompiler -fPIC -I$ROOT/gpu -c $ROOT/gpu/cusky_spchol.cu -o $B/cusky_spchol.o >> $LOG/nvcc_cusky.txt 2>&1 || { cat $LOG/nvcc_cusky.txt; exit 6; }
    nvcc -O3 -std=c++17 -gencode arch=compute_80,code=sm_80 -gencode arch=compute_90,code=sm_90 -fmad=false -Xcompiler -fPIC -I$ROOT/brisk -I$ROOT/gpu -c $ROOT/gpu/cusky_stage_asm.cu -o $B/cusky_stage_asm.o >> $LOG/nvcc_cusky.txt 2>&1 || { cat $LOG/nvcc_cusky.txt; exit 6; }
    gcc -O2 -fopenmp -std=gnu11 -Wall -Wextra -Wno-unused-parameter -I$ROOT/brisk/amd -I$ROOT/gpu -c $ROOT/gpu/cusky_struct.c -o $B/cusky_struct.o > $LOG/gcc_struct.txt 2>&1 || { cat $LOG/gcc_struct.txt; exit 6; }
    cp -p $ROOT/gpu/cusky_spchol.h $ROOT/gpu/cusky_struct.h $ROOT/gpu/cusky_stage_asm.h $B/
    build_variant cusky $ROOT/brisk "-ffunction-sections -fdata-sections -DCUSKY_GPU -DCUSKY_PROF -DCUSKY_DUMP -DCUSKY_ASMPROBE -DCUSKY_GPUASM -DCUSKY_DENSE -DCUSKY_CPUFAST -DCUSKY_SPGPU -DCUSKY_STRUCT -I$ROOT/gpu" "-Wl,--gc-sections -lgmp $B/cusky_dense.o $B/cusky_prof.o $B/cusky_asm.o $B/cusky_stage_asm.o $B/cusky_dn.o $B/cusky_spchol.o $B/cusky_struct.o -L$CUDA_HOME/lib64 -Wl,-rpath,$CUDA_HOME/lib64 -lcusolver -lcublas -lcudart -lstdc++"
fi
if [ "$WHAT" = test ] || [ "$WHAT" = all ]; then
    nvcc -O3 -std=c++17 -gencode arch=compute_80,code=sm_80 -gencode arch=compute_90,code=sm_90 -fmad=false -Xcompiler -fopenmp -I$ROOT/gpu -o $ROOT/bin/test_backend \
        $ROOT/tools/test_backend.cu $ROOT/gpu/cusky_dense.cu -lcusolver -lcublas -Xlinker -rpath -Xlinker $CUDA_HOME/lib64 -L$OB -Xlinker -rpath -Xlinker $OB -l:libopenblas.so.0 > $LOG/nvcc_test.txt 2>&1 || { cat $LOG/nvcc_test.txt; exit 7; }
    nvcc -O3 -std=c++17 -gencode arch=compute_80,code=sm_80 -gencode arch=compute_90,code=sm_90 -fmad=false -Xcompiler -fopenmp -I$ROOT/gpu -o $ROOT/bin/test_dense_contract \
        $ROOT/tools/test_dense_contract.cu $ROOT/gpu/cusky_dn.cu -lcusolver -lcublas -Xlinker -rpath -Xlinker $CUDA_HOME/lib64 >> $LOG/nvcc_test.txt 2>&1 || { cat $LOG/nvcc_test.txt; exit 7; }
    echo "test_backend, test_dense_contract: built $(date -Is)" >> $LOG/build_env.txt
fi
echo "build.sh $WHAT: done"
