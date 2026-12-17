# Running the MCP on the Hive host

Served this way, staff need no Python, no `uv`, no repository checkout and no service-account
password. They point their MCP client at a URL and present a token.

Nothing here is added to the Hive repository. This overlay and the nginx snippet beside it both
live in `hive-ai-mcp`, so Hive stays byte-for-byte upstream, and the MCP deploys with or without
the `/ai/` sidecar.

## What you are exposing

Read this before running anything.

The tools return real submissions, checker commentary, staff-only rubric scores and `checkers_brief`
notes about named individuals. Behind the URL is a single Hive account with Segel clearance.

The bearer token is therefore a **shared** credential. Everyone who holds it acts as that one
account, and Hive's audit trail cannot tell two holders apart — it authenticates the deployment, not
the person. Treat it as an internal-network secret: hand it out deliberately, and rotate it when
someone leaves.

The server refuses to start without a token, and refuses one shorter than 32 characters. The
container publishes no host port, so the only route in is through Hive's nginx.

## Setup on a remote host, with the script

`setup-remote.sh` does all of the below and verifies the result. It is idempotent: an existing
token is kept, an existing service account is reused, and running it twice changes nothing.

**1. Get the code onto the server**, beside the Hive checkout:

```bash
ssh you@hive-host
cd /path/to/hive-parent          # the directory containing your Hive checkout
git clone <your-hive-ai-mcp-repo-url>
```

The layout the script expects is `hive-ai-mcp/` as a sibling of the Hive checkout. If it lives
elsewhere, pass `--mcp-dir` — as a path *relative to the Hive checkout*, because Compose resolves
overlay paths against the first `-f` file's directory.

**2. Run it** from inside the Hive checkout:

```bash
cd hive
bash ../hive-ai-mcp/deploy/setup-remote.sh --prod --hostname hive.example.com
```

It creates the `hive_ai` service account at Segel clearance with a generated password, writes
`.env.mcp` mode 600, builds the image, starts the container, reloads nginx, and then verifies:
container healthy, 401 without a token, 401 with a wrong one, `initialize` and `tools/list` with
the right one. It prints the client configuration at the end.

If any check fails it stops and says why. An unauthenticated 2xx is treated as a disclosure and
told to you in those words.

Useful flags:

```bash
--allow-from 10.0.0.0/8     # restrict /mcp by source address as well as by token; repeatable
--rotate-token              # replace the token in an existing .env.mcp
--service-account NAME      # a different Hive account (default: hive_ai)
--skip-build                # use an already-loaded hive/mcp image
--insecure                  # skip TLS verification during the checks (self-signed certs only)
--dev                       # also include docker-compose.override.yaml
```

Nothing new needs opening in the firewall: `/mcp` is served by the nginx already on 443.

### If the server cannot reach PyPI

The image build runs `pip install`, so on an air-gapped host build it elsewhere and carry it over:

```bash
# on a machine with internet, from hive-ai-mcp/
docker build -t hive/mcp .
docker save hive/mcp | gzip > hive-mcp.tar.gz
scp hive-mcp.tar.gz you@hive-host:/tmp/

# on the server
gunzip -c /tmp/hive-mcp.tar.gz | docker load
cd hive
bash ../hive-ai-mcp/deploy/setup-remote.sh --prod --hostname hive.example.com --skip-build
```

This matches how Hive itself is built for offline networks: dependencies fetched where there is
internet, application images assembled where there is not.

## Setup by hand

What the script does, if you would rather do it yourself. Run everything from inside `hive`.

**1. Generate a token and write the environment file.**

```powershell
cd <path-to-your-checkout>\hive
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Create `hive/.env.mcp` from `../hive-ai-mcp/deploy/env.mcp.example`:

```
HIVE_MCP_TOKEN=<the token you just generated>
HIVE_USERNAME=hive_ai
HIVE_PASSWORD=<that account's password>
```

Keep this file out of version control; the repository already ignores it.

The account needs `Clearance.Segel` (3) and nothing more. The client is structurally read-only, so
a higher clearance buys nothing and risks more.

**2. Build and start.**

```powershell
# dev
docker compose -f docker-compose.yaml -f docker-compose.override.yaml `
  -f ..\hive-ai-mcp\deploy\docker-compose.mcp.yaml up -d --build hive-mcp nginx

# prod
docker compose -f docker-compose.yaml `
  -f ..\hive-ai-mcp\deploy\docker-compose.mcp.yaml up -d --build hive-mcp nginx
```

`nginx` is included because it has to pick up the new route. Recreating it is safe: the MCP is not
a dependency of nginx, so a stopped MCP yields 502 on `/mcp` and leaves the rest of Hive alone.

**3. Check it.**

```powershell
docker compose ps hive-mcp          # expect: Up (healthy)
curl.exe -sk -o NUL -w "%{http_code}`n" -X POST https://<hive-host>/mcp   # expect: 401
```

A 401 without a token is the correct answer and proves the guard is in front.

## Pointing a client at it

The endpoint is `https://<hive-host>/mcp`, transport **Streamable HTTP**, with an
`Authorization: Bearer <token>` header.

Claude Code:

```powershell
claude mcp add --transport http hive https://<hive-host>/mcp --header "Authorization: Bearer <token>"
```

Codex CLI uses an environment variable for the bearer token:

```bash
export HIVE_MCP_TOKEN='<token>'
codex mcp add hive-mcp --url https://<hive-host>/mcp --bearer-token-env-var HIVE_MCP_TOKEN
```

Keep `HIVE_MCP_TOKEN` available in the environment that launches Codex. Confirm the registration
with `codex mcp list`. Use the final HTTPS URL directly: Codex intentionally refuses an
HTTP-to-HTTPS redirect during the MCP initialization handshake. If an existing registration uses
`http://`, replace it rather than relying on nginx to redirect it:

```bash
codex mcp remove hive-mcp
codex mcp add hive-mcp --url https://<hive-host>/mcp --bearer-token-env-var HIVE_MCP_TOKEN
```

Anything reading `mcpServers` JSON (Claude Desktop, VS Code, Cursor):

```json
{
  "mcpServers": {
    "hive": {
      "type": "http",
      "url": "https://<hive-host>/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

### Certificates

A self-signed or internal-CA certificate will stop every MCP client, because they verify TLS and
most give you no way not to:

```
tls: failed to verify certificate: x509: certificate signed by unknown authority
```

That is the client refusing the certificate, not a fault in the deployment — the same server
answers `curl -k` perfectly well. Trust the certificate rather than working around it per client;
this endpoint carries real student data, and disabling verification would also disable it for
everything else that client talks to.

Hive serves `${HIVE_SSL_PATH}/fullchain.pem` (`./ssl/fullchain.pem` by default). **Check what it is
actually issued for before installing it** — trusting the issuer does not help if the name does not
match, and that failure looks almost identical:

```bash
openssl x509 -in ssl/fullchain.pem -noout -subject -issuer -dates
openssl x509 -in ssl/fullchain.pem -noout -ext subjectAltName
```

The hostname clients use must appear in `subjectAltName`. A modern client ignores the Common Name
entirely, so a certificate naming only the CN will fail even when it looks right.

Then install it as a trusted root on each client machine:

```bash
# Debian / Ubuntu
sudo cp fullchain.pem /usr/local/share/ca-certificates/hive.crt
sudo update-ca-certificates

# macOS
sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain fullchain.pem
```

```powershell
# Windows, elevated. Go-based clients read the Windows store and ignore SSL_CERT_FILE,
# so this is the only route for them.
Import-Certificate -FilePath fullchain.pem -CertStoreLocation Cert:\LocalMachine\Root
```

Restart the client afterwards; most read the trust store once at startup.

If the certificate names the wrong host, reissuing it is the only real fix. Whatever generates
Hive's certificate needs the name clients actually use in `subjectAltName` — clients connect to the
same nginx as browsers, so a certificate that satisfies one satisfies the other.

## Settings

All optional; the defaults are what the overlay ships.

| Variable | Default | Meaning |
|---|---|---|
| `HIVE_MCP_TOKEN` | — | **Required.** Shared bearer token, minimum 32 characters. |
| `HIVE_USERNAME` / `HIVE_PASSWORD` | — | **Required.** The Segel service account. |
| `HIVE_MCP_HIVE_URL` | `http://nginx` | Hive's API, reached on the compose network. |
| `HIVE_MCP_PATH` | `/mcp` | Endpoint path. Changing it means changing `mcp.conf` to match. |
| `HIVE_MCP_TIMEOUT_SECONDS` | `60` | Timeout for one upstream Hive request. |
| `HIVE_MCP_PROXY_READ_TIMEOUT` | `300s` | How long nginx waits for a report. |
| `HIVE_MCP_ALLOWED_HOSTS` | unset | Set to enable DNS-rebinding protection, naming every hostname clients use. Leave unset when nginx is the only thing in front. |
| `HIVE_MCP_ALLOW_DIRECTIVES` | empty | nginx access control for `/mcp`, e.g. `allow 10.0.0.0/8; deny all;`. What `--allow-from` sets. |

A note on `--allow-from`: nginx sees the address the request *arrives* from, which behind Docker is
usually the bridge gateway rather than the client's own address. Get the range wrong and every
caller gets 403 before the token is read. The script checks for exactly this and tells you which
of the two it is rather than leaving you to guess.

## Why it talks to nginx rather than core

The generated contract holds the paths the OpenAPI spec describes — `/api/core/assignments/` and
so on — and those exist only on nginx. Its `proxy_pass http://core:3000/` strips the `/api/core`
prefix, so core itself serves those routes at `/`. Pointing the MCP straight at `core:3000` returns
404 for every call. The extra internal hop costs nothing measurable: a full feedback report over
485 assignments takes about four seconds end to end.

## Rotating the token

Change `HIVE_MCP_TOKEN` in `hive/.env.mcp` and recreate the container:

```powershell
docker compose -f docker-compose.yaml -f ..\hive-ai-mcp\deploy\docker-compose.mcp.yaml up -d hive-mcp
```

nginx does not hold the token and does not need restarting. Every client keeps working until it
next connects, then needs the new value.

## Turning it off

```powershell
docker compose -f docker-compose.yaml -f ..\hive-ai-mcp\deploy\docker-compose.mcp.yaml `
  stop hive-mcp
```

To remove the route as well, bring the stack up without this overlay: `mcp.conf` is only mounted
here, so nginx never learns about `/mcp` at all.
