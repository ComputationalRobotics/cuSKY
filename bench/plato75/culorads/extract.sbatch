#!/bin/bash
#SBATCH -p test
#SBATCH -c 4
#SBATCH --mem=8G
#SBATCH -t 00:30:00
#SBATCH -J culorads-extract
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/culorads_install/extract-%j.out
# cuLoRADS 1.1.0 release archive: checksum verification against the published .sha256 file and extraction only
# (nothing from the package is executed here).
set -u
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/culorads; A=cuLoRADS-1.1.0-linux-x86_64
cd $D/download
echo "== $(date -Is) $(hostname); $(ldd --version | head -1)"
echo "== published checksum file:"; cat $A.tar.zst.sha256
echo "== GitHub release asset digest (API, 2026-11-14): sha256:6f055f8866d2c985db4d042862ca1e2f39bc23c5fa6adcf4012470bc6bf7496c"
sha256sum -c $A.tar.zst.sha256 || { echo "CHECKSUM MISMATCH: stop"; exit 2; }
# the README's fallback for a tar without zstd support (Rocky 8's tar 1.30)
if [ -d $D/$A ]; then echo "== already extracted"; else (cd $D && zstd -dc download/$A.tar.zst | tar -xf -) || { echo "extraction failed"; exit 3; }; fi
cd $D/$A && ls -la && du -sh . && cat VERSION
echo "== internal manifest (SHA256SUMS) check:"; [ -f SHA256SUMS ] && sha256sum --check --quiet SHA256SUMS && echo "internal manifest OK"
echo "== highest GLIBC symbol versions required by the binaries:"
for f in bin/cuLoRADS.bin $(find lib libexec -name '*.so*' -type f 2>/dev/null); do objdump -T $f 2>/dev/null | grep -o 'GLIBC_[0-9.]*'; done | sort -t. -k2,2n -k3,3n -u | tail -5
echo "== file types:"; file bin/cuLoRADS bin/cuLoRADS.bin
echo "done $(date -Is)"
