# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Rules

- **Keep this file up to date.** When you learn something new about the project, change conventions, add tools, or discover important patterns, update the relevant section of this file so future instances benefit.
- **No inline imports.** All imports go at the top of the file (Python and TypeScript).
- **Never suppress lint/type errors** (`# type: ignore`, `# noqa`, `@ts-ignore`, `eslint-disable`, etc.) unless there is absolutely no other way. If you must add one, explicitly tell the user what you did and why, and ask for permission before committing.

## Project Overview

Hive is a full-stack LMS (Learning Management System) with a Django backend, React/TypeScript frontend, and PowerSync for offline-first real-time calendar sync. Everything runs via Docker Compose, orchestrated by `manage_hive.py`.

## Architecture

- **Backend (`core/`)**: Django 5.2 + DRF, PostgreSQL (logical replication), Redis, Celery for async tasks. Python 3.13, managed with `uv`.
- **Frontend (`frontend/`)**: React 19, TypeScript, Vite, MUI 7, TanStack Router (file-based routing), TanStack Query, Redux. Yarn 4 with PnP (Plug'n'Play, so no `node_modules`, dependencies live in `.yarn/cache/` as zips). Packages with native binaries (e.g. `better-sqlite3`, `@powersync/node`) must be unplugged via `docker compose exec frontend yarn unplug <pkg>` so their `.so`/`.node` files are accessible on disk.
- **PowerSync**: Offline-first sync layer. Backend generates JWT tokens (`core/core/api/powersync.py`), frontend uses `@powersync/web` + Drizzle ORM (`frontend/src/powersync/`). Sync streams split by Django app in `images/powersync/streams/` (assembled at container start by `entrypoint.sh`). Main config in `images/powersync/powersync.yaml.template`. Streams enforce student visibility rules server-side (not client-side filtering).
- **API codegen**: OpenAPI spec generated from backend (`api/core.yaml`) → Orval generates React Query hooks into `frontend/src/backend/api/core.ts`.
- **Docker services**: core, frontend, powersync, nginx, database (PostgreSQL), redis, grafana, prometheus, pgadmin, flower, rediscommander, cadvisor.

## Common Commands

### Management CLI (`manage_hive.py`)

```bash
./manage_hive.py --env dev init          # First-time setup (build, migrate, create superuser, load data)
./manage_hive.py --env dev start         # Build and start all services
./manage_hive.py --env dev down          # Stop all services
./manage_hive.py --env dev generate_api  # Regenerate OpenAPI spec + Orval hooks
./manage_hive.py --env dev build_deps    # Rebuild base Docker images
./manage_hive.py --env dev rebuild_powersync  # Rebuild PowerSync after stream changes
./manage_hive.py backup_db --filename out.sql   # Backup database
./manage_hive.py load_db --filename out.sql     # Restore database
```

### Backend (Django)

```bash
# Run all tests
docker compose exec core pytest

# Run a single test file
docker compose exec core pytest core/tests/schedule/test_tasks.py

# Run a single test
docker compose exec core pytest core/tests/schedule/test_tasks.py::test_name -k "test_name"

# Make/run migrations (NEVER manually create migration files, always generate and edit afterwards if needed)
docker compose exec core python manage.py makemigrations
docker compose exec core python manage.py migrate

# Django shell
docker compose exec core python manage.py shell
```

### Frontend

All yarn/node commands run inside Docker. Never run yarn on the host:
```bash
docker compose exec frontend yarn add -D <package>
docker compose exec frontend yarn lint
docker compose exec frontend yarn tsc --noEmit
docker compose exec frontend yarn test
```

### Linting (all via pre-commit, runs in Docker)

```bash
uv run pre-commit run --all-files        # Run all hooks
uv run pre-commit run ruff\ lint --all-files   # Ruff lint only
uv run pre-commit run mypy --all-files         # Mypy only
uv run pre-commit run eslint --all-files       # ESLint only
uv run pre-commit run prettier --all-files     # Prettier only
uv run pre-commit run tsc --all-files          # TypeScript check only
```

## Backend Structure (`core/core/`)

Django apps follow a consistent pattern: `models.py`, `views.py`, `serializers.py`, `filtersets.py`, `signals.py`, `urls.py`.

Key apps:
- **management/**: Users, organizations, classes, clearance-based permissions
- **course/**: Programs → Subjects → Modules → Exercises (hierarchical curriculum)
- **schedule/**: Calendar events, lessons, daily reviews, event categories. Uses denormalized fields for PowerSync sync.
- **assignments/**: Queue-based exercise assignment
- **queues/**: Work queue system
- **tags/**: Tagging system

Settings use `django-environ` reading from `/.env` (prefixed `HIVE_*`). The `TYPE_CHECKING=True` env var loads `.env` for mypy.

## Frontend Structure (`frontend/src/`)

- **`routes/`**: TanStack Router file-based routing. Components private to a route go in `-components/` subdirectories.
- **`powersync/`**: PowerSync integration, schema (Drizzle), connector, context, hooks, provider.
- **`backend/api/core.ts`**: Auto-generated (Orval). Do not edit manually. **After any backend serializer/view change**, regenerate with `./manage_hive.py --env dev generate_api`.
- **`components/`**: Shared UI components.
- **`store/`**: Redux store (redux-toolkit + redux-persist).
- **`filters/`**: Filter UI components.

## Code Style & Linting

### Python
- **Ruff**: `select = ["ALL"]` with specific ignores. Line length 120. Migrations excluded.
- **Mypy**: Strict mode, all checks enabled. Uses `django-stubs` and `drf-stubs`. Custom stubs in `core/stubs/`.
- **Pytest**: `DJANGO_SETTINGS_MODULE=core.settings`, verbose output (`-vv`).

### TypeScript/JavaScript
- **Arrow functions only**: Always use arrow function syntax (`const foo = () => {}`), never `function` declarations. Exception: TypeScript function overloads, which require the `function` keyword.
- **ESLint**: typescript-eslint strict + stylistic, react/react-hooks plugins, zero warnings allowed (`--max-warnings 0`).
- **Prettier**: Configured via `.prettierrc.json`.
- **TSC**: `--noEmit` strict mode, target ES2022, path alias `src/*`.

## Student Visibility Rules

Students must only see data they are authorized to access. This applies across the entire system (API, PowerSync, frontend):
- Students only see events for classes they belong to.
- Students must NOT see hidden events (`hidden_from_students`).
- Students must NOT see lesson or attendee data.
- Events with `hide_metadata_from_students` must have their title/description nulled out for students.
- Staff sees everything.

## PowerSync Conventions

PowerSync is the offline-first sync layer. Reads come from client-side SQLite (synced from Postgres WAL), writes go through DRF API endpoints via the PowerSync connector. These conventions ensure consistency across all layers.

### FK Field Naming
Serializer FK fields use `_id` suffix with `source=` pointing to the Django model field:
```python
category_id = PrimaryKeyRelatedField(source="category", queryset=EventCategory.objects.all())
```
This matches the DB column name, PowerSync stream column, and frontend Drizzle schema. The connector passes data straight through with zero field mapping.

### UUID Primary Keys
All models inherit from `UUIDModel` (`core/api/models.py`), which uses `UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`. PowerSync clients generate UUIDs client-side and send them on create, so serializers that PowerSync writes to must use `UUIDModelSerializer` (`core/api/serializers.py`) instead of plain `ModelSerializer`. `UUIDModelSerializer` makes `id` writable on create but read-only on update. The field is only included when `"id"` appears in `Meta.fields`. Streams still need `id::text as id` in their SELECT because Postgres `uuid` is not `text`.

### No Name Aliases, Fix at the Source
Never use `db_table`, `db_column`, or stream aliases to paper over naming mismatches. If a DB table or column has a bad name, rename it with a migration. Names should be correct and consistent across all layers (model, DB, serializer, stream, frontend schema). Short-term convenience creates long-term legacy debt.

### Junction / Through Tables
- Always use **explicit through models** for M2M relationships (not Django's implicit auto-generated tables).
- FK field names must be descriptive and unambiguous (e.g., `attendee_class` not `class`).
- Converting implicit → explicit: `SeparateDatabaseAndState` migration to register the model, then rename columns/tables to match Django's defaults.
- Flat URL pattern: `/api/core/<app>/<table-with-hyphens>/` (e.g., `/api/core/schedule/event-attendees/`).

### Stream Naming
- **Stream names** are prefixed with the lowest clearance that can access them: `student_`, `checker_`, `staff_`, or `admin_`. Example: `staff_schedule_event`, `student_schedule_event`. Stream names affect bucket management only, not client-side table names (which come from the source table in the FROM clause).
- **Column names** match DB column names exactly. No aliases, fix names at the source.
- Stream files live in `images/powersync/streams/`, one per Django app (e.g., `schedule.yaml`, `management.yaml`). Assembled by `entrypoint.sh` at container start. **After changing stream files, always run `./manage_hive.py --env dev rebuild_powersync`** to rebuild the image and recreate the container. A simple restart won't pick up changes since streams are baked into the image.
- **SQL in streams**: Stream queries run on the **Postgres replication side**, so Postgres-style casts (`id::text`) work. However, **parameter expressions** (e.g. in WHERE clauses using `token_parameters`) are evaluated in SQLite, so use `CAST(x AS INTEGER)` there, not `x::int`.

### Testing Requirements
- **Backend**: All models, views, serializers, and permissions must have tests. Permission logic (who can read/write what) is especially critical.
- **PowerSync read permissions**: Any sync stream filtering (student visibility, class-based access, day-only filtering) must be tested in the **frontend E2E tests** (`frontend/tests/powersync/`). These tests connect to the real PowerSync service as different users and verify what data actually syncs. Unit tests cannot catch stream rule bugs.
- **E2E test pattern**: Seed test data via `e2e_db` management command, then use `withSyncedDb()` to connect as different users and assert on synced rows. Use admin API calls to change program settings between test cases.

### PowerSync Maintenance

**Daily compaction** of bucket storage runs at 03:00 via `cron` inside the `hive-powersync` container (`images/powersync/crontab` → `/scripts/compact.sh`). To trigger compaction manually: `./manage_hive.py --env <dev|prod> compact_powersync`.

### Adding a New Table to PowerSync (Checklist)
1. **Model**: If junction with implicit through → create explicit through model, migrate
2. **Stream**: Add to `powersync.yaml.template`, columns match DB
3. **Schema**: Add Drizzle table to `frontend/src/powersync/schema.ts`
4. **Serializer**: `UUIDModelSerializer` with `_id` suffix FK fields
5. **ViewSet**: `@Permission` decorators; junction tables: POST+DELETE only
6. **URL**: Register in app's `urls.py`
7. **Connector**: Add one line to `TABLE_ENDPOINTS` in `connector.ts`
8. **API regen**: `./manage_hive.py --env dev generate_api`
9. **Update consumers**: Fix non-PowerSync frontend code using old Orval field names

## Build & Deployment

The system is designed for **air-gapped / offline networks**. The Docker build is split into two stages:
1. **Base images** (`base.Dockerfile`) built with internet access, runs `yarn install` to fetch all dependencies into the Yarn PnP cache. Built via `./manage_hive.py --env dev build_deps`.
2. **Application images** (`Dockerfile`) built offline from the base images, no network access needed. The production frontend stage only copies the built `dist/` output (no node_modules/unplugged).

Frontend tests use `@powersync/node` (a devDependency with native binaries). It is not included in production builds.

## Environment

- Timezone: `Asia/Jerusalem` (configured via `HIVE_TIME_ZONE`)
- Default dev users: superuser (created during init), students `checker0`, `segel1-3`, `checker4-6`, `hanich7-194` (password: `123`)
- Schedule mode configured via `HIVE_SCHEDULE_MODE` (internal/external)
- User scale: up to ~50 staff, ~20 checkers (using the system at a time), ~150 students at the high end; smaller deployments ~3 staff, ~10 students

## Versioning

Semantic versioning. Version bumped across `core/pyproject.toml`, `frontend/package.json`, `api/core.yaml`, and `CHANGELOG.md` via:
```bash
cd core && uv run bump-my-version bump <patch|minor|major>
```
