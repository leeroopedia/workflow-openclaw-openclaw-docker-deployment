#!/usr/bin/env bash
# Full local Docker deployment for OpenClaw.
# Builds the image, runs onboarding, and starts the gateway.
#
# Usage:
#   ./scripts/deploy-local.sh
#   OPENCLAW_GATEWAY_PORT=9000 ./scripts/deploy-local.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/docker/compose/docker-compose.yml"

IMAGE_NAME="${OPENCLAW_IMAGE:-openclaw:local}"
OPENCLAW_CONFIG_DIR="${OPENCLAW_CONFIG_DIR:-$HOME/.openclaw}"
OPENCLAW_WORKSPACE_DIR="${OPENCLAW_WORKSPACE_DIR:-$HOME/.openclaw/workspace}"

export OPENCLAW_CONFIG_DIR
export OPENCLAW_WORKSPACE_DIR
export OPENCLAW_GATEWAY_PORT="${OPENCLAW_GATEWAY_PORT:-18789}"
export OPENCLAW_BRIDGE_PORT="${OPENCLAW_BRIDGE_PORT:-18790}"
export OPENCLAW_GATEWAY_BIND="${OPENCLAW_GATEWAY_BIND:-lan}"
export OPENCLAW_IMAGE="$IMAGE_NAME"
export OPENCLAW_DOCKER_APT_PACKAGES="${OPENCLAW_DOCKER_APT_PACKAGES:-}"

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Error: $1 is not installed." >&2
    exit 1
  fi
}

require_cmd docker

if ! docker compose version >/dev/null 2>&1; then
  echo "Error: Docker Compose V2 is required (docker compose version)." >&2
  exit 1
fi

# Create host directories
mkdir -p "$OPENCLAW_CONFIG_DIR"
mkdir -p "$OPENCLAW_WORKSPACE_DIR"

# Generate gateway token if not set
if [[ -z "${OPENCLAW_GATEWAY_TOKEN:-}" ]]; then
  if command -v openssl >/dev/null 2>&1; then
    OPENCLAW_GATEWAY_TOKEN="$(openssl rand -hex 32)"
  else
    OPENCLAW_GATEWAY_TOKEN="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  fi
fi
export OPENCLAW_GATEWAY_TOKEN

echo "==> Building Docker image: $IMAGE_NAME"
"$SCRIPT_DIR/build-image.sh"

echo ""
echo "==> Running onboarding (interactive)"
echo "When prompted:"
echo "  - Gateway bind: lan"
echo "  - Gateway auth: token"
echo "  - Gateway token: $OPENCLAW_GATEWAY_TOKEN"
echo "  - Install Gateway daemon: No"
echo ""
docker compose -f "$COMPOSE_FILE" run --rm openclaw-cli onboard --no-install-daemon

echo ""
echo "==> Channel setup (optional)"
echo "  WhatsApp (QR): docker compose -f $COMPOSE_FILE run --rm openclaw-cli channels login"
echo "  Telegram:      docker compose -f $COMPOSE_FILE run --rm openclaw-cli channels add --channel telegram --token <token>"
echo "  Discord:       docker compose -f $COMPOSE_FILE run --rm openclaw-cli channels add --channel discord --token <token>"

echo ""
echo "==> Starting gateway"
docker compose -f "$COMPOSE_FILE" up -d openclaw-gateway

echo ""
echo "Gateway is running."
echo "  Config:    $OPENCLAW_CONFIG_DIR"
echo "  Workspace: $OPENCLAW_WORKSPACE_DIR"
echo "  Port:      $OPENCLAW_GATEWAY_PORT"
echo "  Token:     $OPENCLAW_GATEWAY_TOKEN"
echo ""
echo "Commands:"
echo "  docker compose -f $COMPOSE_FILE logs -f openclaw-gateway"
echo "  curl http://localhost:$OPENCLAW_GATEWAY_PORT/health"
