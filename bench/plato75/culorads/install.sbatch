#!/bin/bash
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem=16G
#SBATCH -t 01:00:00
#SBATCH -J culorads-install
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/culorads_install/install-%j.out
# cuLoRADS 1.1.0 (github.com/COPT-Public/cuLoRADS, binary release, Apache-2.0): the official installation steps
# (README "Install"): checksum, extraction, scripts/verify_install.sh; plus the glibc symbol versions the binaries need
# (the package was built on glibc 2.35; FASRC's Rocky 8 has 2.28).
set -u
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/culorads; A=cuLoRADS-1.1.0-linux-x86_64
cd $D/download
echo "== $(date -Is) $(hostname); $(ldd --version | head -1)"
echo "== published checksum file:"; cat $A.tar.zst.sha256
echo "== GitHub release asset digest (API, 2026-11-14): sha256:6f055f8866d2c985db4d042862ca1e2f39bc23c5fa6adcf4012470bc6bf7496c"
sha256sum -c $A.tar.zst.sha256 || { echo "CHECKSUM MISMATCH: stop"; exit 2; }
sha256sum $A.tar.zst
if [ -d $D/$A ]; then echo "== already extracted"; else (cd $D && tar --zstd -xf download/$A.tar.zst) || { echo "extraction failed"; exit 3; }; fi
cd $D/$A && ls -la && du -sh . && cat VERSION
echo "== verify_install.sh"; ./scripts/verify_install.sh; echo "verify_install exit $?"
echo "== highest GLIBC symbol versions required:"
for f in bin/cuLoRADS.bin $(find lib libexec -name '*.so*' -type f 2>/dev/null | head -400); do objdump -T $f 2>/dev/null | grep -o 'GLIBC_[0-9.]*' ; done | sort -t. -k2,2n -k3,3n -u | tail -5
echo "== file bin/*:"; file bin/cuLoRADS bin/cuLoRADS.bin; head -c 600 bin/cuLoRADS | strings | head -20
echo "== --help:"; ./bin/cuLoRADS --help 2>&1 | head -60
echo "done $(date -Is)"
