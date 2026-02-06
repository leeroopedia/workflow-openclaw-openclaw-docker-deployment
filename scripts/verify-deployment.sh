#!/usr/bin/env bash
# Verify that the OpenClaw gateway is running and healthy.
#
# Usage:
#   ./scripts/verify-deployment.sh
#   ./scripts/verify-deployment.sh http://remote-host:18789
set -euo pipefail

URL="${1:-http://localhost:${OPENCLAW_GATEWAY_PORT:-18789}}"
HEALTH_URL="$URL/health"
TIMEOUT="${HEALTH_TIMEOUT:-10}"

echo "Checking gateway health at: $HEALTH_URL"

if ! command -v curl >/dev/null 2>&1; then
  echo "Error: curl is not installed." >&2
  exit 1
fi

HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout "$TIMEOUT" "$HEALTH_URL" 2>/dev/null || echo "000")

if [[ "$HTTP_CODE" == "200" ]]; then
  echo "Gateway is healthy (HTTP $HTTP_CODE)"
  RESPONSE=$(curl -s --connect-timeout "$TIMEOUT" "$HEALTH_URL" 2>/dev/null)
  echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
  exit 0
elif [[ "$HTTP_CODE" == "000" ]]; then
  echo "Error: Could not connect to $HEALTH_URL" >&2
  echo "" >&2
  echo "Troubleshooting:" >&2
  echo "  1. Is the gateway container running? docker ps | grep openclaw" >&2
  echo "  2. Check logs: docker compose logs openclaw-gateway" >&2
  echo "  3. Verify port mapping: docker port <container-id>" >&2
  exit 1
else
  echo "Warning: Gateway returned HTTP $HTTP_CODE" >&2
  RESPONSE=$(curl -s --connect-timeout "$TIMEOUT" "$HEALTH_URL" 2>/dev/null)
  echo "$RESPONSE" >&2
  exit 1
fi
