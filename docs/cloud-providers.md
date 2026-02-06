# Cloud Provider Deployment Guides

This document covers deploying OpenClaw on various cloud providers using Docker.

## Fly.io

### Public Deployment

Fly.io provides the simplest cloud deployment path with built-in persistent volumes,
HTTPS termination, and health monitoring.

**Requirements:**
- `flyctl` CLI installed and authenticated
- A Fly.io account (free tier available)

**Steps:**

```bash
# 1. Create the app
fly apps create my-openclaw

# 2. Provision persistent storage
fly volumes create openclaw_data --size 1 --region iad

# 3. Set secrets
fly secrets set OPENCLAW_GATEWAY_TOKEN=$(openssl rand -hex 32)
fly secrets set ANTHROPIC_API_KEY=sk-ant-...

# 4. Deploy
fly deploy --config docker/cloud/fly/fly.toml

# 5. SSH in for onboarding
fly ssh console -a my-openclaw
node dist/index.js onboard --non-interactive --accept-risk

# 6. Verify
curl https://my-openclaw.fly.dev/health
```

### Private Deployment (No Public IP)

Use `fly.private.toml` for deployments that should not be accessible from the public internet.

```bash
fly deploy --config docker/cloud/fly/fly.private.toml

# Access via proxy
fly proxy 3000:3000 -a my-openclaw

# Or via WireGuard
fly wireguard create
```

### Configuration Reference

| Setting | Value | Notes |
|---------|-------|-------|
| VM size | shared-cpu-2x | 2 shared vCPUs |
| Memory | 2048 MB | Sufficient for most workloads |
| Storage | /data volume | Persistent across deploys |
| Port | 3000 (internal) | Mapped to HTTPS externally |

---

## Render.com

### Setup

1. Fork this repository to your GitHub account
2. Create a new **Web Service** on Render
3. Point it to the forked repository
4. Render detects `docker/cloud/render/render.yaml` automatically

### Manual Configuration

Set these environment variables in the Render dashboard:

| Variable | Value |
|----------|-------|
| `PORT` | `8080` |
| `OPENCLAW_STATE_DIR` | `/data/.openclaw` |
| `OPENCLAW_WORKSPACE_DIR` | `/data/workspace` |
| `OPENCLAW_GATEWAY_TOKEN` | *(auto-generated)* |
| `SETUP_PASSWORD` | *(your choice)* |

### Limitations

- Render Starter plan includes 1 GB persistent disk
- Free tier spins down after inactivity (not suitable for always-on bots)
- Upgrade to a paid plan for persistent connections

---

## GCP (Google Cloud Platform)

### Compute Engine + Docker

```bash
# 1. Create a VM
gcloud compute instances create openclaw-vm \
  --machine-type=e2-small \
  --zone=us-central1-a \
  --image-family=debian-12 \
  --image-project=debian-cloud \
  --boot-disk-size=20GB

# 2. SSH into the VM
gcloud compute ssh openclaw-vm --zone=us-central1-a

# 3. Install Docker
curl -fsSL https://get.docker.com | bash
sudo usermod -aG docker $USER
newgrp docker

# 4. Clone and deploy
git clone https://github.com/leeroopedia/workflow-openclaw-openclaw-docker-deployment.git
cd workflow-openclaw-openclaw-docker-deployment
./scripts/deploy-local.sh

# 5. Access via SSH tunnel
gcloud compute ssh openclaw-vm --zone=us-central1-a -- -N -L 18789:127.0.0.1:18789
```

---

## Hetzner Cloud

### Setup

```bash
# 1. Create server via hcloud CLI or web console
hcloud server create \
  --name openclaw \
  --type cx22 \
  --image debian-12 \
  --location nbg1

# 2. SSH in
ssh root@<server-ip>

# 3. Install Docker
curl -fsSL https://get.docker.com | bash

# 4. Clone and deploy
git clone https://github.com/leeroopedia/workflow-openclaw-openclaw-docker-deployment.git
cd workflow-openclaw-openclaw-docker-deployment
./scripts/deploy-local.sh
```

### Recommended Instance Types

| Type | vCPU | RAM | Cost | Notes |
|------|------|-----|------|-------|
| cx22 | 2 | 4 GB | ~$4/mo | Minimum recommended |
| cx32 | 4 | 8 GB | ~$7/mo | Better for multiple agents |

---

## DigitalOcean

### Droplet + Docker

```bash
# 1. Create droplet (use Docker marketplace image for pre-installed Docker)
doctl compute droplet create openclaw \
  --size s-1vcpu-2gb \
  --image docker-20-04 \
  --region nyc1

# 2. SSH in
ssh root@<droplet-ip>

# 3. Clone and deploy
git clone https://github.com/leeroopedia/workflow-openclaw-openclaw-docker-deployment.git
cd workflow-openclaw-openclaw-docker-deployment
./scripts/deploy-local.sh
```

---

## General Cloud Tips

### Security

- Always use `OPENCLAW_GATEWAY_TOKEN` for authentication
- Bind gateway to `lan` inside Docker, but restrict host-level access with firewall rules
- Use SSH tunnels or Tailscale rather than exposing the gateway port publicly
- Keep secrets in the cloud provider's secret management (not in config files)

### Persistence

- Always mount a persistent volume for `/data` or `~/.openclaw`
- Without persistence, all configuration and sessions are lost on container restart
- Test persistence by restarting the container and verifying `openclaw health`

### Monitoring

- Use the `/health` endpoint for uptime monitoring
- Set up alerts on container restarts
- Check logs periodically: `docker compose logs --tail 100 openclaw-gateway`
