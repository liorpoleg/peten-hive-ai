# Deployment guide

This covers taking this repository from a networked machine to a running Hive
instance, including a fully offline / air-gapped target. Read the whole thing
before starting — the air-gapped path has one step (image transfer) that's easy
to get wrong.

## Prerequisites (on the target machine)

- Docker + Docker Compose (v2, with the `docker compose` CLI plugin)
- Git, Python 3, and `uv` (only needed if you'll run component test suites there;
  not required just to run the stack)
- Enough free RAM for Docker's VM/daemon. **This stack runs 16 containers.** We
  found the hard way that a Docker Desktop VM capped at ~3.7GB total memory is
  not enough once the stack is fully up — builds and even `docker compose stop`
  started hanging/erroring under memory pressure, which escalated into Docker
  Desktop and the underlying VM becoming unresponsive. Budget **at least 6-8GB**
  of RAM dedicated to Docker, more if anything else will run alongside it.
- Open the ports this stack publishes by default: `80`, `443`, `3000`, `5678`
  (dev-only debugger), `2999`, `5432`. Change these in `hive/docker-compose*.yaml`
  if they conflict with something else on the host.

## Step 1 — Configure environment and TLS

```bash
cp hive.env.example hive/.env
chmod 600 hive/.env
```

Edit `hive/.env` and replace every `CHANGE_ME` (8 of them as of writing) with
real, random values — in particular `HIVE_SECRET_KEY`, `HIVE_CORE_DATABASE_PASSWORD`,
`HIVE_DATABASE_ADMIN_PASSWORD`, `HIVE_GRAFANA_DATABASE_PASSWORD`,
`HIVE_GRAFANA_ADMIN_PASSWORD`. Also set `HIVE_HOSTNAME_PLAIN` to the actual
hostname/IP the deployment will be reached at — **this is the single most common
first-deploy mistake**: if it doesn't match how clients actually connect, nginx's
TLS and Hive's own CSRF/host checks will reject requests in ways that are
confusing to debug (symptoms: blank pages, 400s, or the browser refusing the
connection before Hive ever sees it).

TLS certificates go under `hive/ssl/` (`fullchain.pem`, `privkey.pem`,
`dhparam.pem`, `ca.pem` if using a self-signed CA for the AI callback) — see
`hive/ssl/ssl.conf` for the expected layout. These are never committed; generate
real ones for your deployment. A self-signed certificate works but every client
(browser, MCP client) will need to explicitly trust it — see
`hive-ai-mcp/deploy/README.md`'s "Certificates" section for how to install a
self-signed cert as a trusted root on Linux/macOS/Windows.

## Step 2 — Networked deployment (has internet access)

```bash
cd hive
./manage_hive.py --env prod --ai init     # first time only: builds, migrates, seeds
./manage_hive.py --env prod --ai start    # every subsequent start
docker compose -f docker-compose.yaml -f docker-compose.ai.yaml ps
```

Drop `--ai` to run upstream Hive without the AI sidecar/MCP overlay. Use
`--env dev` instead of `--env prod` only for local development (adds hot-reload
bind mounts and a debug port; still needs internet to build).

If this machine has internet access and is also your **final** target, you're
done — skip to Step 4 (verification).

## Step 3 — Air-gapped deployment (no internet on the target)

`docker compose build`/`init` reaches out to Docker Hub, GitHub Container
Registry, PyPI, and npm — none of which are reachable from an air-gapped
network. The fix used throughout this project (see
`hive-ai-mcp/deploy/README.md`'s "If the server cannot reach PyPI" section for
the same pattern applied to one component) is: **build everything on a
networked machine, export the images, carry them over.**

### 3a. On a networked machine (this one, if you're following along)

Build every image first:

```bash
cd hive
docker compose -f docker-compose.yaml -f docker-compose.override.yaml -f docker-compose.ai.yaml build
```

Then export every `hive/*` image in one shot:

```bash
docker save $(docker images --format '{{.Repository}}:{{.Tag}}' | grep '^hive/') \
  | gzip > hive-images.tar.gz
```

This produces one archive with all `hive/core`, `hive/frontend`, `hive/nginx`,
`hive/ai`, `hive/mcp`, `hive/database`, `hive/redis`, `hive/grafana`,
`hive/prometheus`, `hive/cadvisor`, `hive/flower`, `hive/rediscommander`,
`hive/tempo`, `hive/otel-collector`, `hive/powersync`, `hive/pgadmin` images (plus
their `-base` intermediate images — harmless to include, not required at
runtime). Expect this archive to be several GB.

### 3b. Transfer to the air-gapped machine

Move onto physical media (USB/external drive) or whatever your organization's
approved air-gap transfer process is:

- This entire repository (already configured per Step 1 — or do Step 1 on the
  target instead, your choice)
- `hive-images.tar.gz`

### 3c. On the air-gapped machine

```bash
gunzip -c hive-images.tar.gz | docker load
cd hive
./manage_hive.py --env prod --ai init     # first time only
```

`init` still runs fine offline — it only orchestrates already-loaded images
(`docker compose up`, migrations, seed commands), none of which need network
access. If `init` tries to `build` anything and fails on a network error, that
means an image wasn't actually loaded — check `docker images` for the full
`hive/*` list above before re-running.

For later starts:

```bash
./manage_hive.py --env prod --ai start
```

## Step 4 — Verify it's actually serving traffic

Container "Up" is not the same as "working" — the app needs a moment to finish
booting workers after containers start:

```bash
docker compose -f docker-compose.yaml -f docker-compose.ai.yaml ps      # all should be Up/healthy
docker logs hive-core --tail 40                                          # watch for gunicorn "Booting worker" lines
curl -sk -o /dev/null -w "%{http_code}\n" https://localhost/             # expect 200 once core is up
```

If you get a `curl: (28) Operation timed out` on the first request right after
`start`, that's usually just the backend still booting its Gunicorn workers —
retry after ~10-20 seconds rather than assuming it's broken.

## Debugging tips / things to notice

- **`docker stats` hanging with no output, or builds silently stalling for
  minutes with zero log growth**, are both signs of Docker running low on
  memory, not a code or network problem — see the RAM note in Prerequisites.
  If this happens, check `docker info | grep -i memory` and `docker ps -a` for
  anything else competing for resources before assuming the build is broken.
- **A stuck `docker compose stop`/`down`** that errors on one container instead
  of stopping cleanly is a sign the Docker daemon itself is already struggling
  (same root cause as above) — don't keep retrying it blindly; free up
  resources first (stop other stacks, raise Docker's memory limit) and then
  retry.
- **`ALLOWED_HOSTS = ["*"]`** is hardcoded in `hive/core/core/settings.py` (not
  read from an environment variable). This disables Django's Host-header
  validation. In a genuinely isolated/air-gapped network this is low real risk;
  if this deployment will ever sit behind a network that isn't fully trusted,
  harden this before going further.
- **`./manage_hive.py ... init` runs `createsuperuser` interactively** — it
  needs a real TTY (run it directly in a terminal/SSH session, not through
  something that redirects stdin).
- **Default dev/dummy users** (only seeded in `--env dev`, not `--env prod`)
  all use the password `123` — never deploy `--env dev` anywhere reachable by
  real users.
- **Self-signed certificate warnings** in the browser are expected unless you
  installed a real or trusted-CA certificate — see Step 1.
- Backup/restore: `./manage_hive.py backup_db --filename out.sql` and
  `./manage_hive.py load_db --filename out.sql` (see `hive/README.md` for the
  full operational details, including log/metrics locations and the
  monitoring stack under `/grafana/`, `/prometheus/`, `/pgadmin/`, `/flower/`,
  `/rediscommander/`, `/cadvisor/`, all staff/admin-only behind nginx's
  `auth_request`).
