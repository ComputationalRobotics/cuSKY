#!/bin/bash
#SBATCH --cpus-per-task=16
#SBATCH --mem=220G
#SBATCH --time=02:45:00
set -eo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
py="$HOME/cusky-bench-env/bin/python"
if [[ $1 == run || $1 == pack || $1 == retest ]]; then
    source /etc/profile.d/lmod.sh
    module load gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01
    export CORES
    CORES=$("$py" bench/pick_cores.py 12 0)
    export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1 OMP_DYNAMIC=FALSE
else
    export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
fi
exec "$py" bench/plato75_current/brisk_pair.py "$1"
