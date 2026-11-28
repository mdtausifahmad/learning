#!/usr/bin/env bash
# Sends checkout requests in a loop so every signal has data to show.
# Usage: scripts/load.sh [base-url] [duration-seconds] [parallel-workers]
#   scripts/load.sh                                 # localhost:8080, 60 s, 4 workers
#   scripts/load.sh http://localhost:8080 300 8
set -euo pipefail

BASE_URL="${1:-http://localhost:8080}"
DURATION="${2:-60}"
WORKERS="${3:-4}"

worker() {
  local end=$((SECONDS + DURATION))
  while (( SECONDS < end )); do
    local items=$((RANDOM % 8 + 1))
    local amount=$((RANDOM % 20000 + 500))
    curl -s -o /dev/null -w '%{http_code}\n' --max-time 10 \
      -H 'Content-Type: application/json' \
      -d "{\"customerId\":\"c-$((RANDOM % 50))\",\"items\":${items},\"amountCents\":${amount}}" \
      "${BASE_URL}/api/checkout" || echo "000"
    sleep 0.$((RANDOM % 4 + 1))
  done
}

echo "Load: ${WORKERS} workers for ${DURATION}s against ${BASE_URL}" >&2
for _ in $(seq "${WORKERS}"); do worker & done | sort | uniq -c
wait
