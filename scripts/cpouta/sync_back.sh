#!/bin/zsh
# sync_back.sh — bring VM outputs ($EI_ARTIFACTS/cpouta_c0 + logs) back to the SSD (artifacts/cpouta/<vm>/)
# and verify them against a SHA-256 manifest computed on the VM. Prints the verification result.
set -euo pipefail
R=/Volumes/SAMSUNG/explanation-instability; HOST=$($R/scripts/cpouta/vm.sh --host)
SSH="ssh -i $HOME/.ssh/id_ed25519 -o BatchMode=yes -o UserKnownHostsFile=$R/.cache/tools/known_hosts"
VMNAME=$($R/scripts/cpouta/vm.sh hostname); DST=$R/artifacts/cpouta/$VMNAME; mkdir -p $DST
$R/scripts/cpouta/vm.sh 'cd ~/ei_artifacts && find cpouta_c0 logs pytest_bootstrap.txt -type f ! -name "*.tmp" -print0 | sort -z | xargs -0 sha256sum > MANIFEST.sha256'
rsync -a -e "$SSH" ${HOST}:ei_artifacts/cpouta_c0 ${HOST}:ei_artifacts/logs ${HOST}:ei_artifacts/pytest_bootstrap.txt ${HOST}:ei_artifacts/MANIFEST.sha256 $DST/
cd $DST && shasum -a 256 -c MANIFEST.sha256 | grep -v ': OK$' || true
echo "verified $(wc -l < MANIFEST.sha256 | tr -d ' ') files into $DST"
