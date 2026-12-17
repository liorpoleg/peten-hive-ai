# Security and local-data policy

## Never commit deployment state

Keep these outside Git in every component and in the umbrella:

- `.env` files, tokens, passwords, and provider/API credentials;
- TLS private keys, certificates generated for a deployment, and local CAs;
- SQL dumps, SQLite databases, Docker volumes, and database restore directories;
- media archives and restored student/course data;
- `node_modules`, virtual environments, caches, and build scratch data.

Use `hive.env.example` only as a placeholder template. Generate independent,
random production secrets and restrict `hive/.env` permissions.

## Flattened snapshot, no preserved upstream history

This repository is a single flattened snapshot of its component trees at a
point in time — it does not preserve or import any component's own Git
history. If an upstream component's real history contains old secrets or key
material, that history is simply not present here, by construction. That does
not make an old key safe if it was ever actually deployed: rotate/revoke
anything that might have been exposed, regardless of whether its history
reaches this repository.

## Pre-publish checks

Run path and content scans against the commit being published, not against a
dirty runtime checkout:

```bash
git ls-tree -r --name-only HEAD | rg -i '(^|/)(\.env|node_modules|\.venv|venv)(/|$)|\.(sql|dump|sqlite3|pem|key|p12|pfx|tar\.gz)$'
git grep -IlE 'BEGIN ([A-Z ]+ )?PRIVATE KEY' HEAD -- .
```

Investigate every match. Never paste secret contents into issues, logs, pull
requests, or chat. If a credential reaches Git, revoke it before attempting any
history cleanup.

## Access and reporting

This is a public repository. Report suspected exposure privately to the
repository owner; do not open a public issue containing operational details or
credentials.
