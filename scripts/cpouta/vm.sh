#!/bin/zsh
# vm.sh — run a command on the current cPouta VM from the Mac:  scripts/cpouta/vm.sh 'cmd'
# The VM address lives in .cache/tools/cpouta_host (untracked). Host keys in .cache/tools/known_hosts.
R=/Volumes/SAMSUNG/explanation-instability
HOST=$(cat $R/.cache/tools/cpouta_host) || { echo "no VM address in .cache/tools/cpouta_host" >&2; exit 1; }
export SSH_OPTS="-i $HOME/.ssh/id_ed25519 -o BatchMode=yes -o UserKnownHostsFile=$R/.cache/tools/known_hosts -o ServerAliveInterval=30"
if [ "$1" = "--host" ]; then echo "ubuntu@$HOST"; exit 0; fi
exec ssh ${=SSH_OPTS} ubuntu@$HOST "$@"
