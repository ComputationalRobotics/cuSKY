#!/bin/bash
#SBATCH -J cusky-web-preview
#SBATCH -p shared
#SBATCH -c 1
#SBATCH --mem=2G
#SBATCH -t 2-00:00:00
#SBATCH -o preview-%j.out
# The cuSKY website's local preview: serves the built site (out/) on the compute node's loopback interface only
# (127.0.0.1:3000). Reach it through an SSH tunnel (website/README.md). Stop it with `scancel <job id>`.
set -euo pipefail
checkout=$(git -C "${SLURM_SUBMIT_DIR:?}" rev-parse --show-toplevel)
cd "$checkout/website"
export PATH=$HOME/cusky-web-env/bin:$PATH
echo "preview: $(date -Is) node $(hostname -s) job ${SLURM_JOB_ID:-?} serving $PWD/out"
echo "tunnel: ssh -t -L 3000:localhost:3000 $USER@login.rc.fas.harvard.edu ssh -N -L 3000:localhost:3000 $(hostname -s)"
exec node scripts/serve-static.mjs --port 3000
