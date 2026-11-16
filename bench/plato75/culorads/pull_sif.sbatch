#!/bin/bash
#SBATCH -J sif-pull
#SBATCH -p test
#SBATCH -c 4
#SBATCH --mem 16G
#SBATCH -t 00:45:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/culorads_install/pull-%j.out
# Pulls the Docker Official Image ubuntu:22.04 (library/ubuntu, maintained by Canonical) as a Singularity SIF for running
# cuLoRADS 1.1.0 (its executable needs glibc >= 2.34; FASRC's Rocky 8 has 2.28). Resolves the tag to its digests first
# and pulls by the linux/amd64 manifest digest, so the image is pinned; records digests, SIF sha256 and inspect output.
# Never overwrites an existing SIF. Caches go to netscratch (nothing left in the node's /tmp).
set -u
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/culorads/container
SIF=$D/ubuntu-22.04.sif
mkdir -p $D/cache $D/tmp
export SINGULARITY_CACHEDIR=$D/cache SINGULARITY_TMPDIR=$D/tmp
[ -e $SIF ] && { echo "exists: $SIF (not overwriting)"; exit 1; }
date -Is; hostname; singularity --version
TOKEN=$(curl -s "https://auth.docker.io/token?service=registry.docker.io&scope=repository:library/ubuntu:pull" | python3 -I -c 'import sys, json; print(json.load(sys.stdin)["token"])')
curl -s -D $D/index-headers.txt -o $D/index.json -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/vnd.oci.image.index.v1+json" -H "Accept: application/vnd.docker.distribution.manifest.list.v2+json" \
  https://registry-1.docker.io/v2/library/ubuntu/manifests/22.04
unset TOKEN
echo "index digest (tag 22.04): $(grep -i '^docker-content-digest' $D/index-headers.txt | tr -d '\r')"
DIG=$(python3 -I -c 'import sys, json
d = json.load(open(sys.argv[1]))
m = [x for x in d.get("manifests", []) if x.get("platform", {}).get("architecture") == "amd64" and x.get("platform", {}).get("os") == "linux"]
print(m[0]["digest"] if m else "")' $D/index.json)
echo "linux/amd64 manifest digest: $DIG"
if [ -n "$DIG" ]; then REF=docker://ubuntu@$DIG; else REF=docker://ubuntu:22.04; echo "digest not resolved: pulling by tag"; fi
echo "pull: $REF"
singularity pull $SIF $REF 2>&1
rc=$?; echo "pull exit $rc"
[ $rc = 0 ] || exit $rc
sha256sum $SIF | tee $SIF.sha256
echo "source: $REF (tag ubuntu:22.04 on $(date -I))" > $SIF.source
singularity inspect --labels $SIF; singularity inspect --deffile $SIF 2>/dev/null | head
singularity exec $SIF cat /etc/os-release
singularity exec $SIF ldd --version | head -1
ls -la $D
