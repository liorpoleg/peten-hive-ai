# Hive AI Stack

This repository is a self-contained deployment snapshot of the Hive LMS, integrated
with an AI sidecar overlay. It bundles six components as plain, flattened source
trees (not Git submodules) so the whole stack can be cloned, transferred, and
deployed as a single unit — including into an offline / air-gapped environment.

See [`DEPLOYMENT.md`](DEPLOYMENT.md) for step-by-step deployment instructions,
including how to prepare this for an air-gapped target.

## Components

| Path | Role |
|---|---|
| `hive` | LMS, UI, API, and Docker orchestration |
| `assignment-service` | Assignment execution service |
| `autocheck-framework` | Base automatic-checking framework |
| `hive-ai` | AI sidecar and staff workflows |
| `hive-ai-mcp` | Scoped MCP gateway |
| `hive-ai-autocheck` | AI-backed AutoCheck plugin |

Each component keeps its own README with implementation detail. Repository access
does not grant redistribution rights; each component's own license or policy
applies independently.

## Quick start (networked environment)

Docker, Docker Compose, Git, Python, and `uv` are expected. Create configuration
from the redacted template and generate fresh deployment-specific secrets:

```bash
cp hive.env.example hive/.env
chmod 600 hive/.env
```

Replace every `CHANGE_ME`. Do not reuse development credentials in production.
This repository intentionally contains no TLS key or certificate. Create
deployment-specific files under `hive/ssl/` following `hive/ssl/ssl.conf`, and
keep them untracked. For a self-signed AI callback, place the trusted CA at
`hive/ssl/ca.pem` and configure the callback URL and TLS mode in `hive/.env`.

The AI overlay expects `hive-ai` and `hive-ai-mcp` beside `hive`, which is the
layout this repository already provides.

```bash
cd hive
./manage_hive.py --env prod --ai init     # first time only
./manage_hive.py --env prod --ai start    # subsequent starts
docker compose -f docker-compose.yaml -f docker-compose.ai.yaml ps
```

Use `--env dev` instead of `--env prod` for a development stack with hot-reload
bind mounts (requires internet access during build). Drop `--ai` to run upstream
Hive without the AI overlay.

Visit the configured `HIVE_HOSTNAME`; staff AI administration is under `/ai/`,
the MCP connection guide is at `/ai/mcp`, and the MCP endpoint is `/mcp`. The
staff-only collective rubric preview defaults on; student-visible automatic
checking and other AI features remain off until staff enable them.

## Air-gapped deployment

See [`DEPLOYMENT.md`](DEPLOYMENT.md) — the short version is: build images on a
networked machine, `docker save` them, transfer the archive plus this repository
by physical media, then `docker load` and start on the target.

## Data boundary

This repository intentionally excludes `.env` files, credentials, TLS private
keys, database/SQLite backups, Docker volumes, media archives, and course/student
runtime data. See [`SECURITY.md`](SECURITY.md).
