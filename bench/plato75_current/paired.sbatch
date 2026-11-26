#!/bin/bash
#SBATCH --job-name=cusky-paired
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH --cpus-per-task=16
#SBATCH --mem=220G
#SBATCH --time=02:15:00
set -eo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
source /etc/profile.d/lmod.sh
module load gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01
source bench/plato75/campaign.conf
export NT SOLVER_LIMIT_S WALL_LIMIT_S CULORADS_PKG CULORADS_SIF
export PLATO75_CUSKY_BIN="${PLATO75_CUSKY_BIN:-$PWD/bin/cusky-reader}"
export CULORADS_CACHE="/tmp/culorads-cache-$SLURM_JOB_ID"
export PLATO75_CONTAINER_THREADS="--env OMP_NUM_THREADS=$NT --env OPENBLAS_NUM_THREADS=1"
export OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1 OMP_DYNAMIC=FALSE
export CORES
CORES=$("$HOME/cusky-bench-env/bin/python" bench/pick_cores.py "$NT" 0)
exec "$HOME/cusky-bench-env/bin/python" bench/plato75_current/paired.py "$@"
