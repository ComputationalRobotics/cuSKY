#!/bin/bash
#SBATCH -J culo-smoke
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem 200G
#SBATCH -t 01:30:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/culorads_install/smoke-%j.out
# Smoke test of cuLoRADS 1.1.0 in the Ubuntu 22.04 container on one H200, through the campaign's own harness
# (run_one.sh): GPU visible inside the container, package checks, the example, .dat-s and SeDuMi .mat inputs, several
# blocks + an LP block, a 3000x3000 block, a repeat for determinism, --phase2Tol; then the .out.mat structure and the
# independent DIMACS check with both dual-sign conventions; cuSKY's verification path on .dat-s and .mat. Writes
# results/plato75/culorads_install/smoke-<job>/ and netscratch plato75_solutions/smoke-<job>/; deletes nothing.
set -u
R=$HOME/cuSKY; B=$R/bench/plato75; source $B/campaign.conf
J=$SLURM_JOB_ID; S=$R/results/plato75/culorads_install/smoke-$J; SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_solutions/smoke-$J
CAN=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical; PY="$HOME/cusky-bench-env/bin/python3 -I"
mkdir -p $S $SOL
export CULORADS_CACHE=$SOL/cache        # inspectable afterwards (the campaign uses node-local /tmp)
SING="singularity exec --nv --cleanenv -B /n/netscratch,/n/home00 --env CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}"
echo "== host $(hostname) $(date -Is) CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}"
nvidia-smi -L; nvidia-smi --query-gpu=uuid,driver_version,memory.total,memory.used --format=csv
echo "== container $CULORADS_SIF"; cat $CULORADS_SIF.sha256 2>/dev/null; cat $CULORADS_SIF.source 2>/dev/null
$SING $CULORADS_SIF cat /etc/os-release | head -2; $SING $CULORADS_SIF ldd --version | head -1
echo "== GPU inside the container"; $SING $CULORADS_SIF nvidia-smi -L; $SING $CULORADS_SIF nvidia-smi --query-gpu=uuid,driver_version --format=csv
echo "== container start (singularity exec true), 5x"
for i in 1 2 3 4 5; do t0=$(date +%s.%N); $SING $CULORADS_SIF true; t1=$(date +%s.%N); awk -v a=$t1 -v b=$t0 'BEGIN{printf "  %.3f s\n", a-b}'; done
echo "== verify_install.sh"; $SING --env CULORADS_CACHE_DIR=$CULORADS_CACHE $CULORADS_SIF $CULORADS_PKG/scripts/verify_install.sh; echo "  rc $?"
echo "== run_example.sh (tiny, --juliaWarmStart false; first run in a fresh cache)"
t0=$(date +%s.%N); $SING --env CULORADS_CACHE_DIR=$CULORADS_CACHE $CULORADS_SIF $CULORADS_PKG/scripts/run_example.sh $SOL/example > $S/run_example.txt 2>&1; rc=$?; t1=$(date +%s.%N)
echo "  rc $rc wall $(awk -v a=$t1 -v b=$t0 'BEGIN{printf "%.2f", a-b}') s"; tail -4 $S/run_example.txt
# the harness, as in the campaign
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
CORES=$(python3 -I $R/bench/pick_cores.py $NT 0); export CORES CUSKY_TAG CULORADS_PKG CULORADS_SIF SOLVER_LIMIT_S WALL_LIMIT_S NT
echo "== cores $CORES"
spec() { printf '%s\n' "$CONFIGS" | grep "^$1|"; }
L5=$(spec L5); L8=$(spec L8); S8=$(spec S8)
one() {  # config-spec name input run-tag
  local cn=${1%%|*}; bash $B/run_one.sh "$1" $2 $3 $S/$cn/$4 $SOL/$cn/$4 < /dev/null
  printf "  %-4s %-3s %-22s %s\n" $cn $4 $2 "$(grep -o 'wall [0-9.]* exit [0-9-]*' $S/$cn/$4/$2.meta) inner $(cat $S/$cn/$4/$2.inner 2>/dev/null | awk '{printf "%.2f rc %s", $2-$1, $3}') $(grep -o 'gpumem_peak_mib [0-9.?]*' $S/$cn/$4/$2.meta)"
}
echo "== runs (wall = outer incl. container start; inner = cuLoRADS process)"
one "$L5" tiny $CULORADS_PKG/examples/tiny.dat-s r1
one "$L5" tiny $CULORADS_PKG/examples/tiny.dat-s r2
one "$L5" hamming_9_5_6 $CAN/hamming_9_5_6.mat r1
one "$L5" theta102 $CAN/theta102.dat-s r1
one "$L5" theta102 $CAN/theta102.dat-s r2
one "$L5" NH2-.1A1.STO6G.r14 $CAN/NH2-.1A1.STO6G.r14.dat-s r1
one "$L5" G48mc $CAN/G48mc.dat-s r1
one "$L8" hamming_9_5_6 $CAN/hamming_9_5_6.mat r1
one "$S8" tiny $CULORADS_PKG/examples/tiny.dat-s r1
one "$S8" hamming_9_5_6 $CAN/hamming_9_5_6.mat r1
echo "== theta102 determinism: diff of the two logs without timing columns"
diff <(sed -E 's/[0-9]+\.[0-9]+ ?s(econds)?//g; s/\([0-9.]+ seconds\)//g' $S/L5/r1/theta102.log | cut -c1-110) <(sed -E 's/[0-9]+\.[0-9]+ ?s(econds)?//g; s/\([0-9.]+ seconds\)//g' $S/L5/r2/theta102.log | cut -c1-110) | head -20
cmp $SOL/L5/r1/theta102.out.mat $SOL/L5/r2/theta102.out.mat && echo "  theta102 .out.mat identical" || echo "  theta102 .out.mat differ (cmp)"
echo "== .out.mat files"; ls -la $SOL/L5/r1 $SOL/L8/r1 $SOL/example
$PY $B/culorads/inspect_outmat.py $(ls $SOL/L5/r1/*.out.mat $SOL/L8/r1/*.out.mat $SOL/example/*.out.mat) 2>&1 | head -150
echo "== independent check, both dual signs"
for f in $SOL/L5/r1/*.out.mat $SOL/L8/r1/*.out.mat; do
  b=$(basename $f .out.mat); b=${b%.dat-s}; b=${b%.mat}
  if [ $b = tiny ]; then p=$CULORADS_PKG/examples/tiny.dat-s; else p=$(ls $CAN/$b.dat-s $CAN/$b.mat 2>/dev/null | head -1); fi
  for sg in 1 -1; do
    echo "-- $f  problem $p  dual-sign $sg"
    $PY $R/tools/dimacs_check.py $p --culorads $f --dual-sign $sg --out $S/check_$(basename $(dirname $(dirname $f)))_$(basename $(dirname $f))_${b}_sign$sg.json --no-hash 2>&1 | tail -12
  done
done
echo "== cuSKY verification outputs"
for b in tiny hamming_9_5_6; do
  p=$([ $b = tiny ] && echo $CULORADS_PKG/examples/tiny.dat-s || echo $CAN/$b.mat)
  $PY $R/tools/dimacs_check.py $p --brisk $SOL/S8/r1/$b --out $S/check_S8_r1_$b.json --no-hash 2>&1 | tail -8
done
echo "== cache contents"; du -sh $CULORADS_CACHE; find $CULORADS_CACHE -maxdepth 3 | head -40
echo "== done $(date -Is)"
