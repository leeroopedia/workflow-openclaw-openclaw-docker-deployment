# OpenClaw Docker Deployment

> Deploy and run the OpenClaw AI gateway in Docker containers -- locally for development isolation or on cloud providers for persistent 24/7 operation.

## Overview

### What is this?

OpenClaw is an AI agent gateway that connects to messaging platforms (WhatsApp, Telegram, Discord, Slack, and more) and routes conversations through configurable AI agents. This workflow packages the entire gateway into a Docker container so it can run anywhere Docker is available -- from a local laptop to a cloud VM.

### Why use this?

Running OpenClaw directly on a host requires managing Node.js versions, system dependencies, and service lifecycle. Docker deployment solves this by providing a reproducible, isolated environment with persistent storage, automatic restarts, and portable cloud deployment. You get the same behavior whether running on macOS, Linux, or a cloud provider.

### When to use this?

Use this workflow when you want to:

- Run OpenClaw in an isolated container without polluting your host system
- Deploy to a cloud VM for always-on operation
- Manage OpenClaw as a standard Docker Compose service
- Reproduce the exact same deployment across different environments

**Example use cases:**
- Setting up a personal AI assistant accessible 24/7 via messaging platforms
- Deploying OpenClaw on a Fly.io, Render, GCP, or Hetzner VM
- Running OpenClaw in a home lab alongside other Docker services
- Testing OpenClaw configuration changes in an isolated environment

---

## Quick Start

### Prerequisites

- Docker Engine 20.10+ with Docker Compose V2
- 2 GB RAM minimum (4 GB recommended for cloud deployments)
- Port 18789 available (configurable)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-openclaw-openclaw-docker-deployment.git
cd workflow-openclaw-openclaw-docker-deployment
```

### Basic Usage

**Automated local deployment (recommended):**

```bash
./scripts/deploy-local.sh
```

This single command builds the Docker image, runs the onboarding wizard, and starts the gateway.

**Manual step-by-step:**

```bash
# 1. Build the Docker image
./scripts/build-image.sh

# 2. Run onboarding
docker compose -f docker/compose/docker-compose.yml run --rm openclaw-cli onboard --no-install-daemon

# 3. Start the gateway
docker compose -f docker/compose/docker-compose.yml up -d openclaw-gateway

# 4. Verify
curl http://localhost:18789/health
```

---

## Project Structure

```
workflow-openclaw-openclaw-docker-deployment/
├── README.md                          # This file
├── docker/
│   ├── Dockerfile                     # Production image (Node 22, non-root)
│   ├── Dockerfile.sandbox             # Minimal sandbox for tool execution
│   ├── .dockerignore                  # Build context exclusions
│   ├── compose/
│   │   └── docker-compose.yml         # Gateway + CLI service definitions
│   └── cloud/
│       ├── fly/
│       │   ├── fly.toml               # Fly.io public deployment
│       │   └── fly.private.toml       # Fly.io private (no public IP)
│       └── render/
│           └── render.yaml            # Render.com deployment
├── scripts/
│   ├── deploy-local.sh                # Full local deployment automation
│   ├── build-image.sh                 # Docker image build only
│   ├── deploy-fly.sh                  # Fly.io deployment helper
│   └── verify-deployment.sh           # Health check and status verification
├── config/
│   └── defaults.env                   # Default environment variable reference
├── src/
│   ├── setup/
│   │   └── docker_setup.py            # Docker setup automation (Python)
│   ├── health/
│   │   └── health_check.py            # Health verification utilities
│   └── storage/
│       └── volume_config.py           # Volume and storage configuration
└── docs/
    ├── cloud-providers.md             # Cloud deployment guides
    └── troubleshooting.md             # Common issues and solutions
```

**Why this structure?**

This is a DevOps/infrastructure workflow, so the repository is organized around deployment concerns rather than application code. Docker files live together under `docker/`, cloud provider configs are grouped by provider, and operational scripts are in `scripts/`. The `src/` directory contains Python utilities that automate and validate the deployment process programmatically.

---

## Configuration

### Environment Variables

All configuration is done through environment variables, either in a `.env` file or passed directly.

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENCLAW_IMAGE` | Docker image name/tag | `openclaw:local` |
| `OPENCLAW_CONFIG_DIR` | Host path for OpenClaw config | `~/.openclaw` |
| `OPENCLAW_WORKSPACE_DIR` | Host path for agent workspace | `~/.openclaw/workspace` |
| `OPENCLAW_GATEWAY_PORT` | Host port for gateway HTTP | `18789` |
| `OPENCLAW_BRIDGE_PORT` | Host port for bridge service | `18790` |
| `OPENCLAW_GATEWAY_BIND` | Network bind mode | `lan` |
| `OPENCLAW_GATEWAY_TOKEN` | Gateway auth token (auto-generated if empty) | *(random)* |
| `OPENCLAW_DOCKER_APT_PACKAGES` | Extra APT packages to install in image | *(empty)* |
| `OPENCLAW_EXTRA_MOUNTS` | Comma-separated extra volume mounts | *(empty)* |
| `OPENCLAW_HOME_VOLUME` | Named Docker volume for home directory | *(empty)* |
| `OPENCLAW_STATE_DIR` | Override state directory inside container | *(varies by provider)* |

### Cloud Provider Variables

| Provider | Variable | Description |
|----------|----------|-------------|
| Fly.io | `FLY_APP_NAME` | Fly.io application name |
| Fly.io | `FLY_REGION` | Primary deployment region (e.g., `iad`) |
| Render | `SETUP_PASSWORD` | Initial setup password |
| Render | `PORT` | Render-assigned port (default: `8080`) |

---

## Detailed Usage

### Step 1: Build the Docker Image

```bash
# Default build
./scripts/build-image.sh

# With extra system packages
OPENCLAW_DOCKER_APT_PACKAGES="ffmpeg imagemagick" ./scripts/build-image.sh

# Custom image name
OPENCLAW_IMAGE=my-openclaw:v1 ./scripts/build-image.sh
```

The Dockerfile uses a Node.js 22 base image, installs dependencies via pnpm, builds the TypeScript source, and runs as a non-root `node` user for security.

### Step 2: Configure Storage

Storage is handled via Docker volumes that map host directories into the container:

```
Host: ~/.openclaw           → Container: /home/node/.openclaw
Host: ~/.openclaw/workspace → Container: /home/node/.openclaw/workspace
```

For custom storage locations:

```bash
OPENCLAW_CONFIG_DIR=/path/to/config \
OPENCLAW_WORKSPACE_DIR=/path/to/workspace \
./scripts/deploy-local.sh
```

### Step 3: Run Onboarding

```bash
# Interactive mode (recommended for first setup)
docker compose -f docker/compose/docker-compose.yml run --rm openclaw-cli onboard --no-install-daemon

# Non-interactive mode
docker compose -f docker/compose/docker-compose.yml run --rm openclaw-cli onboard \
  --non-interactive --accept-risk
```

During onboarding, configure:
- **Gateway bind**: `lan` (required for Docker networking)
- **Gateway auth**: `token` (auto-generated or provide your own)
- **Install daemon**: `No` (Docker Compose manages the lifecycle)

### Step 4: Start the Gateway

```bash
# Start in background
docker compose -f docker/compose/docker-compose.yml up -d openclaw-gateway

# View logs
docker compose -f docker/compose/docker-compose.yml logs -f openclaw-gateway

# Stop
docker compose -f docker/compose/docker-compose.yml down
```

### Step 5: Cloud Deployment (Optional)

#### Fly.io

```bash
# Install flyctl: https://fly.io/docs/hands-on/install-flyctl/
cd docker/cloud/fly

# Create app and volume
fly apps create my-openclaw
fly volumes create openclaw_data --size 1 --region iad

# Set secrets
fly secrets set OPENCLAW_GATEWAY_TOKEN=$(openssl rand -hex 32)
fly secrets set ANTHROPIC_API_KEY=sk-ant-...

# Deploy
fly deploy --config fly.toml
```

For private deployments (no public IP):

```bash
fly deploy --config fly.private.toml

# Access via proxy
fly proxy 3000:3000 -a my-openclaw
```

#### Render.com

1. Fork this repository
2. Create a new Web Service on Render, pointing to the fork
3. Render reads `docker/cloud/render/render.yaml` automatically
4. Set `SETUP_PASSWORD` in the Render dashboard

### Step 6: Verify Access

```bash
# Local deployment
./scripts/verify-deployment.sh

# Or manually
curl http://localhost:18789/health

# Remote deployment via SSH tunnel
ssh -N -L 18789:127.0.0.1:18789 user@your-server &
curl http://localhost:18789/health

# Fly.io
fly proxy 18789:3000 -a my-openclaw &
curl http://localhost:18789/health
```

---

## Adding Messaging Channels

After the gateway is running, connect messaging platforms:

```bash
# WhatsApp (QR code scan)
docker compose -f docker/compose/docker-compose.yml run --rm openclaw-cli channels login

# Telegram
docker compose -f docker/compose/docker-compose.yml run --rm openclaw-cli channels add \
  --channel telegram --token <bot-token>

# Discord
docker compose -f docker/compose/docker-compose.yml run --rm openclaw-cli channels add \
  --channel discord --token <bot-token>

# Check channel status
docker compose -f docker/compose/docker-compose.yml exec openclaw-gateway \
  node dist/index.js channels status --probe
```

---

## Development

### Running the Python Utilities

```bash
pip install -r requirements.txt

# Validate Docker setup
python -m src.setup.docker_setup --validate

# Check deployment health
python -m src.health.health_check --url http://localhost:18789

# Show volume configuration
python -m src.storage.volume_config --show
```

### Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

---

## References

- [OpenClaw Repository](https://github.com/openclaw/openclaw)
- [Docker Installation Guide](https://docs.openclaw.ai/install/docker)
- [Fly.io Deployment Guide](https://docs.openclaw.ai/install/fly)
- [GCP Deployment Guide](https://docs.openclaw.ai/install/gcp)
- [Hetzner Deployment Guide](https://docs.openclaw.ai/install/hetzner)
- [Channel Configuration](https://docs.openclaw.ai/channels)

---

## License

MIT License. See [LICENSE](LICENSE) for details.
