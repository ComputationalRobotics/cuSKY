#!/bin/bash
#SBATCH --job-name=cusky-pair-check
#SBATCH --partition=shared
#SBATCH --cpus-per-task=4
#SBATCH --mem=100G
#SBATCH --time=02:00:00
set -eu
exec "$HOME/cusky-bench-env/bin/python" "$SLURM_SUBMIT_DIR/bench/plato75_current/check_pair.py"
