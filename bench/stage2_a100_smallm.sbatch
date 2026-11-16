#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 02:00:00
#SBATCH -J cusky-smallm
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage2_a100_smallm/slurm-%j.out
# Stage 2: does the GPU path ever slow BRISK down at small dense Schur orders (1,000 <= m < 3,500)? The threshold
# CUSKY_GPU_MINM (default 1000) is set from this. Same node, same 8 pinned cores for brisk-ref, cusky and cusky -mixed 0.
OUT=$HOME/cuSKY/results/stage2_a100_smallm NTH=8 STEP=runs LARGE=" " REPEATS=" " \
SMALL="e_moment_stable_17_0.5_2_2 vibra4 hand taha1b buck5 BH2_2A1_STO-6GN7r14g1T2 CH2_1A1_STO-6GN8r14g1T2 NH2-.1A1.STO6G.r14 tiger_texture biggs spar060-020-1_LS G40_mb rendl1_2000_1e-6 foot H3O+_1-A1_STO-6GN10r16g1T2_5 NH3_1-A1_STO-6GN10r16g1T2_5 Bex2_1_5 Bst_jcbpaf2 neu2c taha1a e_moment_quadknap_17_100_0.5_2_2 trto5 vibra5 swissroll" \
bash $HOME/cuSKY/bench/stage2_h200.sh
