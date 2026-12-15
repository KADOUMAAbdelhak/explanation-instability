#!/bin/zsh
# push_inputs.sh — copy processed development-cohort inputs (artifacts/pilot cache only; never raw data)
# to the VM and verify SHA-256 on both sides. Writes results/summary/cpouta/inputs_sha256.txt.
set -euo pipefail
R=/Volumes/SAMSUNG/explanation-instability; cd $R/artifacts
FILES=(pilot/pilot_data.npz pilot/pilot_meta.parquet pilot/pilot_baselines.parquet pilot/pilot_excluded.parquet
       pilot/probe_replacements.csv pilot/pilot_daily7.npy)
HOST=$($R/scripts/cpouta/vm.sh --host); SSH_OPTS="-i $HOME/.ssh/id_ed25519 -o BatchMode=yes -o UserKnownHostsFile=$R/.cache/tools/known_hosts"
mkdir -p $R/results/summary/cpouta
shasum -a 256 $FILES > $R/results/summary/cpouta/inputs_sha256.txt
$R/scripts/cpouta/vm.sh 'mkdir -p ~/ei_artifacts/pilot'
scp -q ${=SSH_OPTS} $FILES ${HOST}:ei_artifacts/pilot/
scp -q ${=SSH_OPTS} $R/results/summary/cpouta/inputs_sha256.txt ${HOST}:ei_artifacts/inputs_sha256.txt
$R/scripts/cpouta/vm.sh 'cd ~/ei_artifacts && sha256sum -c inputs_sha256.txt'
