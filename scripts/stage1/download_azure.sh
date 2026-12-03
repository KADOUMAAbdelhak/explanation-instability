#!/bin/bash
# Resumable, verified download of Azure Public Dataset V2 (DESIGN §14.5).
# Input: docs/azure_v2_files.tsv (expected bytes, URL). Output: data/raw/azure/<file>, appended to data/MANIFEST.tsv.
# Each file: curl with resume -> size must equal expected -> SHA-256 -> manifest -> chmod a-w. Re-running skips done files.
set -uo pipefail
cd "$(dirname "$0")/../.."
source env.sh || exit 1
OUT="$EI_DATA/raw/azure"; mkdir -p "$OUT"
MAN="$EI_DATA/MANIFEST.tsv"
JOBS="${JOBS:-4}"
one() {
  exp="$1"; url="$2"; f="$OUT/$(basename "$url")"
  [ -f "$f" ] && [ ! -w "$f" ] && return 0                      # done (read-only marker)
  for attempt in 1 2 3 4 5; do
    curl -sS -fL --retry 5 --retry-delay 10 --connect-timeout 30 -C - -o "$f.part" "$url" && break
    echo "$(date -u +%FT%TZ) retry $attempt $url" >&2; sleep 20
  done
  got=$(stat -f %z "$f.part" 2>/dev/null || echo 0)
  if [ "$got" != "$exp" ]; then echo "$(date -u +%FT%TZ) SIZE MISMATCH $url got=$got exp=$exp" >&2; return 1; fi
  mv "$f.part" "$f"
  sha=$(shasum -a 256 "$f" | cut -d' ' -f1)
  printf "%s\t%s\t%s\t%s\t%s\n" "data/raw/azure/$(basename "$url")" "$url" "$(date -u +%FT%TZ)" "$exp" "$sha" >> "$MAN"
  chmod a-w "$f"
  echo "$(date -u +%FT%TZ) OK $(basename "$url") $exp"
}
export -f one; export OUT MAN
tail -n +2 docs/azure_v2_files.tsv | xargs -P "$JOBS" -L 1 bash -c 'one "$0" "$1"'
n_ok=$(ls "$OUT" | grep -v '\.part$' | wc -l | tr -d ' ')
echo "$(date -u +%FT%TZ) FINISHED: $n_ok files present of $(($(wc -l < docs/azure_v2_files.tsv)-1))"
