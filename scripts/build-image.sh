#!/usr/bin/env bash
# Build the OpenClaw Docker image.
#
# Usage:
#   ./scripts/build-image.sh
#   OPENCLAW_IMAGE=my-openclaw:v1 ./scripts/build-image.sh
#   OPENCLAW_DOCKER_APT_PACKAGES="ffmpeg" ./scripts/build-image.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

IMAGE_NAME="${OPENCLAW_IMAGE:-openclaw:local}"
APT_PACKAGES="${OPENCLAW_DOCKER_APT_PACKAGES:-}"

echo "Building Docker image: $IMAGE_NAME"

if [[ -n "$APT_PACKAGES" ]]; then
  echo "Extra APT packages: $APT_PACKAGES"
fi

docker build \
  --build-arg "OPENCLAW_DOCKER_APT_PACKAGES=${APT_PACKAGES}" \
  -t "$IMAGE_NAME" \
  -f "$ROOT_DIR/docker/Dockerfile" \
  "$ROOT_DIR"

echo "Image built: $IMAGE_NAME"
