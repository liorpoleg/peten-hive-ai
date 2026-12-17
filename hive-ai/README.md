# hive-ai

The Hive AI sidecar. Runs beside Hive, never inside it.

## Hive AI stack integration

This repository is the sidecar component of a private AI-enhancement deployment
stack built on top of Hive.
It is checked out beside `hive`, where Hive's `main` branch loads it through
`docker-compose.ai.yaml`. Keep sidecar code here and Hive-owned API/UI or
orchestration changes in Hive; do not copy either history into the
other repository.

The early two-file overlay constraint has been retired: the integration now
includes deliberate Hive backend and frontend changes while this service remains
an independent repository.

## Current capabilities

- **Staff configuration surface at `/ai/`** — feature toggles, quotas, model provider, per-task base
  prompts, an "AI Persona" markdown document per program, an audit log, and the unhelpful flag.
  The UI is English, matching Hive's own; course content it displays (program names, personas,
  prompts) is Hebrew-first and rendered with `dir="auto"` so each value picks its own direction.
  It is built to Hive's own visual language rather than a look of its own — see below.
- **The budget ledger** — per-student, cross-feature, keyed by Hive's `Assignment`, durable and
  idempotent, rebuildable from Hive's own data.
- **Explicit rerun credits** — Hive's re-run-autochecks action persists a trusted run identity;
  each deliberate click grants one additional AI check, while Redos and duplicate deliveries do not.
- **Collective AI rubric preview** — Segel can compare every latest submitted response against the
  same numeric staff rubrics, inspect absolute and cohort-relative scores, adjust the deterministic
  blend without another model call, and explicitly confirm before staff-only comments are posted.
  Preview application is retry-safe and is refused if a submission or rubric changed meanwhile.
- **Provider abstraction** — OpenAI-compatible chat, OpenAI Responses, and Azure AI Foundry
  backends, each carrying an egress class that is enforced before the provider is constructed.
  Submission uploads travel as provider-native file/image content rather than being flattened to
  text; unsupported formats are rejected by the selected endpoint rather than silently discarded.
- **Endpoint discovery** — once the endpoint and credential are set, the model field is filled from
  the endpoint itself (`GET /v1/models`, or Azure's deployment listing) instead of being
  transcribed, and Azure's api-version is read out of the endpoint's own refusal of an invalid one.
  Suggestions only: the field stays free text, so an unlisted name still works. Discovery is a real
  connection carrying the course credential, so it goes through the same egress gate as generation
  and is refused above the ceiling identically.
- **A staff-owned egress ceiling** — staff decide where student data may go (`/ai/settings`), so a
  course that trusts a VNet-linked Azure deployment raises the ceiling and selects it. What lives
  in code is the *enforcement*, not the value: a provider exceeding the ceiling in force is
  refused and never stored, and lowering the ceiling below the active provider is refused rather
  than silently discarding it. Defaults to `in_cluster`, so an untouched course has no egress.
  `HIVE_AI_EGRESS_CEILING_LOCKED=true` pins it for a deployment with a policy obligation; off by
  default.
- **Polling ingest** — resumable and idempotent, over Hive's read-only `grafanareader` role.

No model provider is configured, no credential is held, and no model call has been made. Nothing
student-visible is enabled by default. The staff-only collective rubric preview defaults on, but
cannot call a model until staff configure an allowed provider and deliberately generate a preview.

## The UI is Hive's, not the sidecar's

`/ai/` is a room inside Hive, so it is built to look like one. Nothing here is an approximation
of Hive's style: every value was measured from the running frontend and is pinned by a test.

| Borrowed from Hive | Where it comes from |
|---|---|
| Dark palette, `#121212` ground with MUI's elevation overlays | `palette.mode: "dark"` in `frontend/src/theme.tsx` |
| 72px app bar, brand colour, no shadow | `navBarHeight` and `HIVE_APPBAR_COLOR` in `layout/NavBar.tsx` |
| Icon-above-label tabs, not uppercase, white indicator | `layout/Navigation.tsx` |
| Open Sans Variable, and Miriam Libre for editable text | the same `@fontsource` packages the frontend bundles |
| The Material icon set | path data copied from the `@mui/icons-material` build Hive uses |
| The wordmark, and the favicon | fetched live from `/static/`, which nginx already serves |

Two consequences worth knowing:

- **Branding follows Hive.** The app bar reads `HIVE_PRIMARY_COLOR`, `HIVE_APPBAR_COLOR`,
  `HIVE_SITE_TITLE` and `HIVE_LOGO_FILENAME` — the same four variables the frontend reads — and
  derives its hover shade with MUI's own `darken` arithmetic. Rebranding Hive rebrands `/ai/`
  with it, with no second place to edit. A test asserts that no green survives a rebrand.
- **The fonts are vendored, deliberately.** The deployment is air-gapped, so a CDN reference
  would simply fail. Only the Latin and Hebrew subsets ship, 85 KB in total, with both SIL Open
  Font License notices. The Hebrew subsets are not optional: course content is Hebrew-first, and
  a Latin-only build renders every persona in a fallback face.

Assets are mounted under `/ai/static`, so nginx's existing `auth_request` covers them too rather
than opening a second unguarded path — a student gets 403 on the stylesheet just as on the pages.

## The invariants live in code, not in prompts

Staff can edit every prompt layer, including the base, so no safety property may rest on prompt
text. What holds regardless of what anyone types:

| Guarantee | Enforced by |
|---|---|
| Student writing never travels further than **staff have chosen to permit** | the egress ceiling, checked before a provider is constructed (`egress.py`, `providers/registry.py`) |
| Submission files are never silently lost | raw Base64 crosses the autocheck boundary; provider adapters emit native file/image content items |
| Oversized or malformed files do not consume quota | request validation runs before `Ledger.try_spend`; direct inputs are limited to less than 50 MB each and combined |
| A model rejecting a file format cannot cause a `Redo` | provider input rejections become explicit skipped checks after the metered attempt |
| A refused provider cannot be activated later | the refusal happens before the configuration is persisted |
| Listing an endpoint's models is gated like calling it | `registry.discover_models` builds through `build_provider`; there is no unguarded path |
| `checkers_brief` reaches an off-cluster provider only after explicit staff opt-in | `RedactionPolicy.for_egress` and the course redaction setting |
| Quota is respected | `Ledger.try_spend`, called before generation, never after |
| A replayed event cannot double-charge or double-grant | natural keys with UNIQUE constraints |
| Budget refreshes on human action only | there is no student-triggered grant path |
| `/ai/` is staff-only | nginx `auth_request`, plus a clearance check in the sidecar |
| A dead sidecar cannot take Hive down | request-time DNS resolution in `ai.conf`; no `depends_on` on nginx |

## Layout

```
src/hive_ai/
  config.py            environment-backed settings
  egress.py            egress classes, the ceiling, endpoint classification, redaction policy
  providers/           one interface, three backends, one gate (registry.build_provider)
                       listing.py: the shared shape of "what do you serve?" and its failures
  store/               sqlite state: ledger, settings, previews, audit log, feedback, watermarks
  hive/                identity through core, analytical reads through grafanareader
  ingest/              polling on last_updated
  web/                 the /ai/ surface
    app.py             routes and the shared render context
    labels.py          human names for stored keys (ai_autocheck -> "AI check on submission")
    formatting.py      stored UTC timestamps rendered in the course's time zone
    templates/         base.html holds the chrome; _icons.html holds the Material glyphs
    static/            the stylesheet and the two vendored typefaces
```

## Development

```powershell
uv sync --group dev
uv run ruff check .
uv run mypy
uv run pytest
```

`test_guide.md` holds the reproducible verification, including the negative checks.
