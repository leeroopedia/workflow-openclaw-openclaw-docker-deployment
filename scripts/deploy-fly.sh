#!/usr/bin/env bash
# Deploy OpenClaw to Fly.io.
#
# Prerequisites:
#   - flyctl installed (https://fly.io/docs/hands-on/install-flyctl/)
#   - Authenticated: fly auth login
#
# Usage:
#   FLY_APP_NAME=my-openclaw ./scripts/deploy-fly.sh
#   FLY_APP_NAME=my-openclaw FLY_REGION=lhr FLY_PRIVATE=1 ./scripts/deploy-fly.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
FLY_DIR="$ROOT_DIR/docker/cloud/fly"

APP_NAME="${FLY_APP_NAME:-my-openclaw}"
REGION="${FLY_REGION:-iad}"
PRIVATE="${FLY_PRIVATE:-0}"

if ! command -v fly >/dev/null 2>&1; then
  echo "Error: flyctl is not installed." >&2
  echo "Install: https://fly.io/docs/hands-on/install-flyctl/" >&2
  exit 1
fi

# Select config template
if [[ "$PRIVATE" == "1" ]]; then
  CONFIG_TEMPLATE="$FLY_DIR/fly.private.toml"
  echo "Using private deployment (no public ingress)"
else
  CONFIG_TEMPLATE="$FLY_DIR/fly.toml"
  echo "Using public deployment"
fi

# Create a working copy with the correct app name and region
WORK_CONFIG="$(mktemp)"
sed -e "s/^app = .*/app = \"$APP_NAME\"/" \
    -e "s/^primary_region = .*/primary_region = \"$REGION\"/" \
    "$CONFIG_TEMPLATE" > "$WORK_CONFIG"

echo "==> Creating Fly.io app: $APP_NAME (region: $REGION)"
fly apps create "$APP_NAME" 2>/dev/null || echo "App $APP_NAME already exists"

echo "==> Creating persistent volume"
fly volumes create openclaw_data \
  --app "$APP_NAME" \
  --size 1 \
  --region "$REGION" \
  --yes 2>/dev/null || echo "Volume may already exist"

echo "==> Setting secrets"
if [[ -z "${OPENCLAW_GATEWAY_TOKEN:-}" ]]; then
  OPENCLAW_GATEWAY_TOKEN="$(openssl rand -hex 32)"
fi
fly secrets set \
  --app "$APP_NAME" \
  "OPENCLAW_GATEWAY_TOKEN=$OPENCLAW_GATEWAY_TOKEN"

echo "==> Deploying"
fly deploy --app "$APP_NAME" --config "$WORK_CONFIG"

rm -f "$WORK_CONFIG"

echo ""
echo "Deployment complete."
echo "  App:   $APP_NAME"
echo "  Token: $OPENCLAW_GATEWAY_TOKEN"

if [[ "$PRIVATE" == "1" ]]; then
  echo ""
  echo "Access via proxy:"
  echo "  fly proxy 3000:3000 -a $APP_NAME"
else
  echo ""
  echo "Public URL: https://$APP_NAME.fly.dev"
fi
