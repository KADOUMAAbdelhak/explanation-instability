#!/bin/bash
# Runs eligibility counting alongside the download, then merge (cohorts) and extraction. Resumable.
cd "$(dirname "$0")/../.." && source env.sh || exit 1
S=scripts/stage1/azure_eligibility.py
until grep -q FINISHED data/logs/azure_download.log; do python $S count || exit 1; sleep 60; done
python $S count && python $S merge && python $S extract && echo "PIPELINE DONE"
