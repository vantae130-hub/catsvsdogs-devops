#!/usr/bin/env bash
# Sends requests for N seconds and counts answers per app version, plus failures.
# Usage: scripts/availability-check.sh <seconds> <url>
END=$((SECONDS + $1)); declare -A n; fail=0
while [ $SECONDS -lt $END ]; do
  v=$(curl -sf -m 3 "$2" | sed -n 's/.*"version":"\([^"]*\)".*/\1/p')
  if [ -n "$v" ]; then n[$v]=$(( ${n[$v]:-0} + 1 )); else fail=$((fail + 1)); fi
done
for v in "${!n[@]}"; do echo "answered by $v: ${n[$v]}"; done
echo "failed requests: $fail"
