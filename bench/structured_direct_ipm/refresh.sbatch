#!/bin/bash
#SBATCH -c 16
#SBATCH --mem=180G
#SBATCH -t 02:45:00
set -eo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
python=${BENCH_PYTHON:-$HOME/cusky-bench-env/bin/python}
if [[ $1 == time ]]; then
    source /etc/profile.d/lmod.sh
    module load gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01
    export CORES
    CORES=$("$python" bench/pick_cores.py 12 0)
else
    export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
fi
exec "$python" bench/structured_direct_ipm/refresh.py "$1"
