#!/bin/bash
# Builds tools/test_spgpu.c against a cuSKY build directory (BRISK's sparse Cholesky with the structured hooks, the GPU
# factorization object). usage: build_test_spgpu.sh <build tag, e.g. d10>  ->  bin/test_spgpu-<tag>
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); TAG=$1; B=$R/build/cusky-src-$TAG   # (the checkout this script is in)
source /etc/profile.d/lmod.sh 2>/dev/null; module load gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01 >/dev/null 2>&1
CUDA_HOME=$(dirname $(dirname $(command -v nvcc))); OB=$HOME/cuadmm-env/lib
cd $B
gcc -O2 -fopenmp -std=gnu11 -c qpstub.c -o /tmp/qpstub-$$.o
stage_flags=()
stage_objects=()
if [ -f cusky_stage_asm.o ]; then
    stage_flags=(-DCUSKY_TEST_STAGE)
    gcc -O2 -fopenmp -std=gnu11 -Wall -I. -I$R/gpu -c "$R/tools/test_stage_asm.c" -o test_stage_asm.o
    stage_objects=(test_stage_asm.o cusky_stage_asm.o cusky_struct.o)
fi
gcc -O2 -fopenmp -std=gnu11 -Wall "${stage_flags[@]}" -I. -I$R/gpu -c $R/tools/test_spgpu.c -o /tmp/test_spgpu-$$.o
# sparsechol.o needs: nd.o, AMD, the dense GPU hooks (cusky_dn.o, cusky_prof.o) and the GPU factorization
gcc -fopenmp -o $R/bin/test_spgpu-$TAG /tmp/test_spgpu-$$.o sparsechol.o nd.o amd/*.o /tmp/qpstub-$$.o cusky_spchol.o cusky_dn.o cusky_prof.o "${stage_objects[@]}" \
    -L$OB -Wl,-rpath,$OB -l:libopenblas.so.0 -L$CUDA_HOME/lib64 -Wl,-rpath,$CUDA_HOME/lib64 -lcusolver -lcublas -lcudart -lstdc++ -ldl -lm 2>&1 | head -30
rm -f /tmp/qpstub-$$.o /tmp/test_spgpu-$$.o
ls -la $R/bin/test_spgpu-$TAG
