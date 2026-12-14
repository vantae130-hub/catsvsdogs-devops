#!/usr/bin/env bash
# Evidence helper: runs a command, shows it, and saves the REAL output.
# Usage: scripts/ev.sh <ID> '<command>'      e.g. ev.sh Q1a_04_scale 'kubectl get pods'
# Calling it again with the same ID appends to the same evidence file.
set -o pipefail
ID="$1"; shift; CMD="$*"
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/evidence"
mkdir -p "$DIR"
{
  echo "# Sharon Mathew | 2547247 | $(date '+%Y-%m-%d %H:%M:%S') | $CMD"
  bash -o pipefail -c "$CMD" 2>&1
  code=$?
  printf "\n# exit code: %s\n\n" "$code"
  exit $code
} | tee -a "$DIR/$ID.txt"
