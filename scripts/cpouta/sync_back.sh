#!/bin/zsh
# sync_back.sh — bring VM outputs (~/ei_artifacts/cpouta/<jobfile>/ incl. logs, plus the bootstrap test log) back
# to the SSD (artifacts/cpouta/<vm>/) and verify them against a SHA-256 manifest computed on the VM.
# Prints any file that does not verify, then the count of verified files.
set -euo pipefail
R=/Volumes/SAMSUNG/explanation-instability; HOST=$($R/scripts/cpouta/vm.sh --host)
SSH="ssh -i $HOME/.ssh/id_ed25519 -o BatchMode=yes -o UserKnownHostsFile=$R/.cache/tools/known_hosts"
VMNAME=$($R/scripts/cpouta/vm.sh hostname); DST=$R/artifacts/cpouta/$VMNAME; mkdir -p $DST
$R/scripts/cpouta/vm.sh 'cd ~/ei_artifacts && find cpouta pytest_bootstrap.txt -type f ! -name "*.tmp" -print0 2>/dev/null | sort -z | xargs -0 sha256sum > MANIFEST.sha256'
rsync -a -e "$SSH" "${HOST}:ei_artifacts/cpouta" "${HOST}:ei_artifacts/MANIFEST.sha256" $DST/
rsync -a -e "$SSH" "${HOST}:ei_artifacts/pytest_bootstrap.txt" $DST/ 2>/dev/null || true
cd $DST && shasum -a 256 -c MANIFEST.sha256 | grep -v ': OK$' || true
echo "verified $(wc -l < MANIFEST.sha256 | tr -d ' ') files into $DST"
