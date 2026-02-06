# Troubleshooting

Common issues and solutions when deploying OpenClaw with Docker.

## Container Won't Start

### Symptom: Container exits immediately

**Check logs:**
```bash
docker compose -f docker/compose/docker-compose.yml logs openclaw-gateway
```

**Common causes:**
- Missing or invalid config file: Run onboarding first
- Port already in use: Change `OPENCLAW_GATEWAY_PORT`
- Permission denied on volume mounts: Ensure host directories are writable

### Symptom: "port is already allocated"

Another process is using port 18789. Either stop it or use a different port:

```bash
OPENCLAW_GATEWAY_PORT=19000 docker compose -f docker/compose/docker-compose.yml up -d
```

---

## Health Check Fails

### Symptom: `curl http://localhost:18789/health` returns "Connection refused"

1. Verify the container is running: `docker ps | grep openclaw`
2. Check the gateway bind mode is set to `lan` (required for Docker networking)
3. Verify port mapping: `docker port <container-id>`

### Symptom: Health check returns 401

The gateway requires authentication. Pass the token:

```bash
curl -H "Authorization: Bearer $OPENCLAW_GATEWAY_TOKEN" http://localhost:18789/health
```

---

## Volume Mount Issues

### Symptom: Config changes don't persist after restart

Verify volumes are correctly mounted:

```bash
docker inspect <container-id> | grep -A 10 Mounts
```

The config directory should map to `/home/node/.openclaw` inside the container.

### Symptom: Permission denied inside container

The container runs as `node` (uid 1000). Ensure host directories are owned by uid 1000:

```bash
sudo chown -R 1000:1000 ~/.openclaw
```

---

## Build Issues

### Symptom: "pnpm install" fails during Docker build

- Check your internet connection (pnpm fetches packages from the registry)
- Try building with `--no-cache`: `docker build --no-cache -f docker/Dockerfile .`
- If behind a proxy, set `HTTP_PROXY` and `HTTPS_PROXY` build args

### Symptom: Build is very slow

- The first build downloads all dependencies and compiles TypeScript
- Subsequent builds use Docker layer caching for the dependency install step
- Ensure `.dockerignore` is present to exclude unnecessary files from the build context

---

## Cloud Provider Issues

### Fly.io: "No machines running"

```bash
fly machines list -a my-openclaw
fly machines start <machine-id> -a my-openclaw
```

### Fly.io: Volume not found

Volumes are region-specific. Ensure the volume and machine are in the same region:

```bash
fly volumes list -a my-openclaw
```

### Render: Service keeps restarting

Check that the health check endpoint is accessible. Render pings `/health` to determine
if the service is ready. If the gateway takes time to start, the health check may time out
and trigger a restart loop.

---

## Channel Connection Issues

### WhatsApp QR code doesn't appear

The QR code requires an interactive terminal. Run with `-it` flags:

```bash
docker compose -f docker/compose/docker-compose.yml run --rm -it openclaw-cli channels login
```

### Telegram bot doesn't respond

1. Verify the bot token: `docker compose run --rm openclaw-cli channels status --probe`
2. Check the gateway bind mode is `lan` (needed for outbound connections)
3. Verify DNS resolution works inside the container:
   `docker compose exec openclaw-gateway nslookup api.telegram.org`
