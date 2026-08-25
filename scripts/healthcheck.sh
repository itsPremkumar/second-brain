#!/usr/bin/env bash
set -euo pipefail
URL="${1:-http://localhost:3000/health}"
TIMEOUT="${2:-5}"
echo "Checking health at: ${URL}"
response=$(curl -s -o /dev/null -w "%{http_code}" --max-time "${TIMEOUT}" "${URL}" 2>/dev/null || echo "000")
if [ "${response}" = "200" ]; then
    echo "HEALTHY: Second Brain API is responding (HTTP ${response})"
    exit 0
else
    echo "UNHEALTHY: Second Brain API returned HTTP ${response}"
    exit 1
fi
