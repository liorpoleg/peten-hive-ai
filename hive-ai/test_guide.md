# Test guide — Phase 2 (sidecar skeleton)

## Privacy scrubber sync

`src/hive_ai/scrub.py` is vendored verbatim from `../hive-ai-mcp/src/hive_mcp/scrub.py`. Both
repositories must install offline, which rules out a git dependency or a private index, so the
copy is deliberate.

Drift is enforced, not merely documented: `tests/test_scrub_sync.py` in **both** repositories pins
the same SHA-256 digest, so changing one copy without carrying it across fails both builds.
The digest is taken over newline-normalised text, so a CRLF checkout does not fail spuriously.

- `scrub.py` — `635fcde892e025e6889ded6a7289fa4564cac20a274882698a52c6ce20079123`

Sync, then re-pin the digest in both suites:

```powershell
Copy-Item ../hive-ai-mcp/src/hive_mcp/scrub.py src/hive_ai/scrub.py
```

Reproducible evidence for the sidecar and the two-file Hive branch. Commands are PowerShell.
No model provider is configured, no credential is held, and no model call is made anywhere in this
guide.

Judge everything here on **mechanical** criteria only. The instance runs `dummy_db`, whose text is
English lorem ipsum from `factory.Faker("paragraph")`. Nothing about output quality can be assessed
against it.

## 1. Deterministic checks

```bash
cd hive-ai-stack/hive-ai
uv sync --frozen --group dev
uv run ruff check .
uv run mypy
uv run pytest
```

Expected: ruff clean, `mypy --strict` clean, 183 tests passing. Warnings are
errors (`filterwarnings = ["error", ...]`), with one third-party Starlette deprecation ignored
because nothing in this repo can act on it.

The tests that matter most, by name:

| Test | Invariant |
|---|---|
| `test_default_ceiling_refuses_public_internet` | student writing cannot leave the network by default |
| `test_staff_can_raise_the_ceiling_and_then_trust_azure` | staff own where student data may go |
| `test_lowering_the_ceiling_below_the_active_provider_is_refused` | a ceiling change never silently discards config |
| `test_checkers_brief_can_be_enabled_for_a_trusted_public_internet_provider` | the explicit staff opt-in is honoured for trusted managed infrastructure |
| `test_underdeclared_endpoint_cannot_slip_past_the_ceiling` | declaring a public endpoint "in_cluster" is refused |
| `test_checkers_brief_needs_opt_in_for_public_internet` | checker notes stay withheld from off-host providers by default |
| `test_checker_notes_reach_an_opted_in_public_internet_provider` | opted-in checker context reaches the generation request |
| `test_replayed_spend_does_not_double_charge` | a replayed ingest event cannot spend twice |
| `test_manual_autocheck_rerun_refreshes_budget_once_per_run` | each explicit rerun grants exactly once |
| `test_a_redo_does_not_refresh_budget` | a Redo earns no AI budget |
| `test_hive_persists_manual_autocheck_reruns` | pins the trusted trigger value that rule depends on |
| `test_budget_is_shared_across_features` | one budget per student, not one per feature |
| `test_rebuild_converges_on_the_live_ledger` | a rebuild reproduces the ledger, never inflates it |
| `test_dashboard_refuses_a_hanich` | the sidecar refuses students even if reached directly |
| `test_provider_exceeding_the_ceiling_is_refused_and_not_stored` | a refused provider cannot be activated later |
| `test_the_ai_branch_adds_exactly_two_files_and_edits_none` | the Hive branch invariant |
| `test_the_page_wears_hives_branding_not_a_hardcoded_one` | rebranding Hive rebrands `/ai/` |
| `test_the_stylesheet_and_both_typefaces_are_served` | the air-gapped deployment needs no CDN |
| `test_the_hebrew_subset_is_present_because_course_content_is_hebrew` | Hebrew does not fall back |
| `test_every_stored_key_has_a_label` | no raw column name reaches the screen |
| `test_timestamps_are_shown_in_the_courses_time_zone` | stored UTC, displayed local |
| `test_discovery_is_refused_above_the_ceiling` | listing an endpoint is egress too, and gated the same |
| `test_discovery_cannot_be_used_to_underdeclare_an_endpoint` | detection is not a way around the classifier |
| `test_discovery_needs_no_model_name_but_generation_still_does` | the only check discovery relaxes, and its limit |
| `test_the_newest_stable_version_beats_a_newer_preview` | a withdrawable preview is the last resort |
| `test_a_catalog_is_never_offered_for_a_different_endpoint` | stale deployment names are worse than none |

## 2. The load-bearing compose assumption

The whole zero-edit branch design rests on compose merging a volume into the existing `nginx`
service. Verify it before trusting anything built on top:

```powershell
cd C:\Users\iboros\Downloads\hive-ai-stack\hive
docker compose -f docker-compose.yaml -f docker-compose.ai.yaml config --format json |
  python -c "import json,sys; [print(v.get('source'),'->',v.get('target')) for v in json.load(sys.stdin)['services']['nginx']['volumes']]"
```

Expected: all eight upstream mounts intact, plus
`images/nginx/sites-enabled/ai.conf -> /etc/nginx/templates/sites-enabled/ai.conf.template`.
Verified: compose concatenates `volumes` across files; nothing upstream is replaced.

Then confirm nginx actually renders and loads it:

```powershell
docker exec hive-nginx ls -l /etc/nginx/templates/sites-enabled/
docker exec hive-nginx ls -l /etc/nginx/sites-enabled/
docker exec hive-nginx nginx -T | Select-String "hive_ai_upstream"
```

Expected: `ai.conf.template` mounted, `ai.conf` rendered by the entrypoint's envsubst, and the
`include sites-enabled/*.conf` glob picking it up. envsubst leaves nginx variables such as
`$hive_ai_upstream` untouched, because it only substitutes names that exist as environment
variables.

## 3. Start the stack with the sidecar

```powershell
cd C:\Users\iboros\Downloads\hive-ai-stack\hive
docker compose -f docker-compose.yaml -f docker-compose.override.yaml -f docker-compose.ai.yaml up -d --build
```

Prod omits `docker-compose.override.yaml`. Omitting `docker-compose.ai.yaml` entirely leaves Hive
exactly as upstream — `ai.conf` is only mounted by that file.

## 4. Clearance gating through nginx

Get tokens (dummy instance, password `123`), then check each surface:

```powershell
'{"username":"segel1","password":"123"}'  | Out-File -Encoding ascii segel.json
'{"username":"hanich7","password":"123"}' | Out-File -Encoding ascii hanich.json
$tok  = ((curl.exe -sk -X POST https://127.0.0.1/api/core/token/ -H "Content-Type: application/json" --data-binary "@segel.json")  | ConvertFrom-Json).access
$htok = ((curl.exe -sk -X POST https://127.0.0.1/api/core/token/ -H "Content-Type: application/json" --data-binary "@hanich.json") | ConvertFrom-Json).access

curl.exe -sk -o NUL -w "%{http_code}`n" https://127.0.0.1/ai/
curl.exe -sk -o NUL -w "%{http_code}`n" https://127.0.0.1/ai/ -H "Cookie: token=$htok"
curl.exe -sk -o NUL -w "%{http_code}`n" https://127.0.0.1/ai/ -H "Cookie: token=$tok"
```

Expected, in order: **401** (no session), **403** (student, blocked by nginx before the sidecar is
reached), **200** (staff). Use `https://127.0.0.1`, not the configured hostname, unless that
hostname resolves locally.

## 5. Acceptance: SSO in, edit a persona, see the audit log

```powershell
curl.exe -sk https://127.0.0.1/ai/personas -H "Cookie: token=$tok"
curl.exe -sk -o NUL -w "%{http_code}`n" -X POST https://127.0.0.1/ai/personas/2 `
  -H "Cookie: token=$tok" -H "Content-Type: application/x-www-form-urlencoded" `
  --data-urlencode "program_name=גדול" --data-urlencode "markdown=# Persona`n`nBe specific."
curl.exe -sk https://127.0.0.1/ai/audit -H "Cookie: token=$tok" | Select-String "persona.updated"
```

Expected: the persona list shows the four seeded programs with their Hebrew names, the POST
returns **303**, and the audit log contains `persona.updated` attributed to `segel1`.

Confirm the write landed, with Hebrew intact:

```powershell
docker exec hive-ai python -c "import sqlite3;print(sqlite3.connect('/var/lib/hive-ai/hive-ai.sqlite3').execute('SELECT program_id, program_name, markdown, updated_by FROM personas').fetchall())"
```

The UI is English, matching Hive's own. Course content it displays is Hebrew-first and rendered
with `dir="auto"`.

## 5a. The chrome is Hive's own

The surface is built to Hive's visual language, so check that the pieces it borrows actually
arrive. All of it is behind the same `auth_request`, so every request needs the staff cookie.

```powershell
# Hive's branding reaches the sidecar's environment.
docker exec hive-ai printenv | Select-String "HIVE_SITE_TITLE|HIVE_LOGO|HIVE_PRIMARY|HIVE_APPBAR"

# ...and is rendered into the page rather than hardcoded.
curl.exe -sk https://127.0.0.1/ai/ -H "Cookie: token=$tok" | Select-String "--brand:|--appbar:|/static/logo.svg"

# The stylesheet and both vendored typefaces are served.
curl.exe -sk -o NUL -w "%{http_code} %{content_type}`n" https://127.0.0.1/ai/static/hive-ai.css -H "Cookie: token=$tok"
curl.exe -sk -o NUL -w "%{http_code} %{content_type}`n" https://127.0.0.1/ai/static/fonts/open-sans-latin-wght-normal.woff2 -H "Cookie: token=$tok"
curl.exe -sk -o NUL -w "%{http_code} %{content_type}`n" https://127.0.0.1/ai/static/fonts/miriam-libre-hebrew-400-normal.woff2 -H "Cookie: token=$tok"

# The wordmark comes from Hive itself, not a second copy.
curl.exe -sk -o NUL -w "%{http_code}`n" https://127.0.0.1/static/logo.svg

# Assets are gated exactly like the pages: a student is refused the stylesheet too.
curl.exe -sk -o NUL -w "%{http_code}`n" https://127.0.0.1/ai/static/hive-ai.css -H "Cookie: token=$htok"
```

Expected: the four `HIVE_*` variables present; `--brand: #0da779`, `--appbar: #0DA779` and
`src="/static/logo.svg"` in the page; **200** with `text/css` and `font/woff2` for the assets;
**200** for the logo; and **403** for a hanich requesting the stylesheet.

Reviewing the pages visually is awkward because nginx's certificate is self-signed and headless
browsers refuse it. Render them instead — the templates and context are the real ones:

```powershell
uv run python -c "from hive_ai.web.app import create_app"   # imports must be clean first
```

then drive the pages through `TestClient` and write the HTML out, rewriting `/ai/static/` to a
relative path. That was how the layout in this phase was checked.

## 6a. Staff choose where student data may go

The ceiling is staff-owned, not baked into the deployment. Verify the full round trip:

```powershell
$azure = "kind=azure_ai_foundry&endpoint=https://course.privatelink.openai.azure.com&model=gpt-deployment&egress_class=network_attached&credential_env_var=HIVE_AI_PROVIDER_KEY"

# Refused under the default ceiling.
curl.exe -sk -X POST https://127.0.0.1/ai/settings/provider -H "Cookie: token=$tok" -d $azure
# Staff raise the ceiling.
curl.exe -sk -X POST https://127.0.0.1/ai/settings/egress -H "Cookie: token=$tok" -d "egress_ceiling=network_attached"
# Now accepted.
curl.exe -sk -X POST https://127.0.0.1/ai/settings/provider -H "Cookie: token=$tok" -d $azure
curl.exe -sk https://127.0.0.1/ai/healthz -H "Cookie: token=$tok"
# Lowering back below the active provider is refused, not silently destructive.
curl.exe -sk -X POST https://127.0.0.1/ai/settings/egress -H "Cookie: token=$tok" -d "egress_ceiling=in_cluster"
# Stand the provider down, then the ceiling can come back down.
curl.exe -sk -X POST https://127.0.0.1/ai/settings/provider/clear -H "Cookie: token=$tok"
curl.exe -sk -X POST https://127.0.0.1/ai/settings/egress -H "Cookie: token=$tok" -d "egress_ceiling=in_cluster"
```

Expected audit trail, oldest first: `provider.refused` → `egress_ceiling.changed` →
`provider.selected` → `egress_ceiling.refused` → `provider.cleared` → `egress_ceiling.changed`.
`/ai/healthz` reports the ceiling in force. Note `/ai/healthz` is behind nginx's `auth_request`,
so it needs the staff cookie like any other `/ai/` path.

## 6b. Detection: pick a model from a list, and let the endpoint name its API version

Standing a provider up used to mean transcribing two things nobody remembers — a deployment name
someone chose in a portal, and an api-version that has to match to the day. Both are asked of the
endpoint instead. Detection commits nothing: it stores no provider, spends nothing, and sends no
student writing.

Against an OpenAI-compatible endpoint (this needs one actually running; the compose stack has none
by default, so a local `vllm`/`llama.cpp`/`ollama` container on `hive-net` is the way to see it):

```powershell
curl.exe -sk -X POST https://127.0.0.1/ai/settings/provider/detect -H "Cookie: token=$tok" `
  -d "kind=openai_compatible&endpoint=http://model:8080&model=&egress_class=in_cluster" |
  Select-String "datalist|detected"
```

Expected: **200** with the page itself rather than a 303 — the list is rendered against the fields
it was detected from, so nothing typed is lost — and a `<datalist id="model-options">` holding
every model the endpoint reports. The field stays a free-text input: the list is a convenience, not
a restriction, so an unlisted name can still be typed.

The negative checks matter more than the happy path:

```powershell
# Above the ceiling: refused before any request leaves.
curl.exe -sk -X POST https://127.0.0.1/ai/settings/provider/detect -H "Cookie: token=$tok" `
  -d "kind=openai_compatible&endpoint=https://api.openai.com&model=&egress_class=public_internet&credential_env_var=HIVE_AI_PROVIDER_KEY" |
  Select-String "exceeds the course ceiling"

# Nothing was stored, and the attempt is in the audit log.
docker exec hive-ai python -c "import sqlite3;print(sqlite3.connect('/var/lib/hive-ai/hive-ai.sqlite3').execute('SELECT key FROM settings').fetchall())"
curl.exe -sk https://127.0.0.1/ai/audit -H "Cookie: token=$tok" | Select-String "provider.detection_failed"
```

Expected: the error names the ceiling, **no `model_catalog` row exists**, and the audit log holds
`provider.detection_failed`. This is the check worth keeping: a listing call is a real connection
carrying the course credential, so it goes through `build_provider` like every other call rather
than around it. A successful detection records `provider.detected` with its egress class.

For Azure, the api-version is read out of the endpoint's own refusal of a deliberately invalid one
(`0000-00-00`) — the data plane has no "list api versions" route, and that error message is the
only place it enumerates them. The newest **stable** version wins over a newer preview, a version
staff typed is kept as-is, and an endpoint that will not answer falls back to
`azure_foundry.DEFAULT_API_VERSION` rather than blocking configuration. All four paths are covered
by unit tests against `httpx.MockTransport`, which is how they can be exercised with no Azure
subscription and no credential:

```powershell
uv run pytest tests/test_providers.py -k "azure or version or discovery" -v
```

## 6. Negative check: the egress ceiling refuses a public provider

```powershell
curl.exe -sk -o NUL -w "%{http_code}`n" -X POST https://127.0.0.1/ai/settings/provider `
  -H "Cookie: token=$tok" -H "Content-Type: application/x-www-form-urlencoded" `
  -d "kind=openai_compatible&endpoint=https://api.openai.com&model=some-model&egress_class=public_internet&credential_env_var=HIVE_AI_PROVIDER_KEY"

docker exec hive-ai python -c "import sqlite3;print(sqlite3.connect('/var/lib/hive-ai/hive-ai.sqlite3').execute('SELECT key FROM settings').fetchall())"
```

Expected: the request returns 303 back to the settings page with an error, **no `provider` row
exists**, and the audit log holds `provider.refused` with the reason. The refusal happens before
the configuration is persisted, so it cannot be activated later by a restart.

## 7. Negative check: a dead sidecar must not take Hive down

```powershell
docker stop hive-ai
curl.exe -sk -o NUL -w "%{http_code}`n" https://127.0.0.1/
curl.exe -sk -o NUL -w "%{http_code}`n" https://127.0.0.1/ai/ -H "Cookie: token=$tok"
docker restart hive-nginx; Start-Sleep 3
docker ps --filter name=hive-nginx --format "{{.Status}}"
curl.exe -sk -o NUL -w "%{http_code}`n" https://127.0.0.1/
docker start hive-ai
```

Expected: Hive serves **200** throughout, `/ai/` returns **502**, and nginx restarts cleanly even
with the sidecar absent. That last step is the one that matters: a literal upstream hostname in
`proxy_pass` would make nginx fail to start with "host not found in upstream" and take all of Hive
down with it. `ai.conf` avoids this with a `resolver` and a variable upstream.

## 8. Ingest

```powershell
docker logs hive-ai --tail 5
docker exec hive-ai python -c "import sqlite3;c=sqlite3.connect('/var/lib/hive-ai/hive-ai.sqlite3');print('observed',c.execute('SELECT COUNT(*) FROM observed_events').fetchone()[0]);print(c.execute('SELECT * FROM ingest_watermarks').fetchall())"
```

Expected: the log reports recorded events, the watermark advances, and a restart resumes from it
rather than replaying. Ingest observes and records only; it triggers nothing in this phase.

## 9. Ledger against real seeded data

```powershell
docker exec hive-ai python -c "
import os
from hive_ai.hive.readonly_db import ReadOnlyHiveDatabase
from hive_ai.store import db
from hive_ai.store.ledger import HiveCounters, Ledger, Quota
database = ReadOnlyHiveDatabase(os.environ['HIVE_AI_READONLY_DATABASE_URL'])
row = database._query('SELECT id, submission_count, total_check_count, manual_check_count FROM assignments_assignment WHERE id = 1037')[0]
reruns = database.manual_autocheck_rerun_ids(row['id'])
ledger = Ledger(db.connect(':memory:'))
counters = HiveCounters(row['submission_count'], row['total_check_count'], row['manual_check_count'])
print(ledger.rebuild(row['id'], counters, Quota(), has_traditional_autocheck=True, manual_autocheck_rerun_ids=reruns))
print(ledger.try_spend(row['id'], feature='ai_autocheck', spend_key='k1', hanich_id=7))
print(ledger.try_spend(row['id'], feature='tutor', spend_key='k2', hanich_id=7))
print(ledger.try_spend(row['id'], feature='tutor', spend_key='k3', hanich_id=7))
print(ledger.rebuild(row['id'], counters, Quota(), has_traditional_autocheck=True, manual_autocheck_rerun_ids=reruns))
"
```

Expected: 1 initial grant (exercise with a traditional autocheck) + 1 explicit autocheck rerun =
2; two spends across *different* features share that budget; the third is denied
`exhausted`; and the second rebuild reports the same `granted=2` rather than inflating it.

## 10. Facts verified against the running instance

- `assignments_assignmentresponse.response_type` holds **strings**, not integers: `Submission`,
  `Work In Progress`, `Comment`, `AutoCheck`, `Done`, `Redo`. Pinned by
  `tests/test_hive_contract.py`.
- `assignments_assignment` carries `last_updated`, `submission_count`, `total_check_count` and
  `manual_check_count` — the polling watermark and the ledger reconciliation inputs.
- `course_exercise` has `on_creation_data` and `segel_brief`, the per-exercise AI config and prompt
  layer homes.
- `management/users/is_segel/` returns an empty 200, so it authorises but does not identify. The
  sidecar resolves the acting user itself via `management/users/me/` for the audit log.
- Hive's dev instance has no `checker0`; the first checker is `checker4`.

## 11. Real-course data

Unchanged from Phase 1: the dump has not been opened, restored, queried, or sent anywhere. Nothing
in this phase touches it.

## 12. Phase 3: the metered AI check (`/ai/internal/check`)

This is the only route by which a model can be reached on behalf of a hanich, and the reason
the autocheck framework needs no provider credential: the credential, the egress ceiling and
the budget all stay on this side of the wire.

```bash
uv run pytest tests/test_checks.py tests/test_check_api.py -v
```

Expected: **56 passed**. Whole suite: `uv run pytest -q` -> **183 passed**.

### 12a. The order of the guards is the design

`run_check` refuses cheaply, then spends, then generates. Nothing before the spend can reach a
model and nothing after it can skip one. Each of these is a test, and each would be a real
failure mode:

| Refusal | Failure would mean |
|---|---|
| `feature_disabled` | An AI check runs in a course that never switched it on |
| `no_provider` | A check attempts a model that was never selected |
| `traditional_autocheck_not_passed` | A model is spent explaining a failure the tests already named |
| `budget_exhausted` | A hanich re-triggers review by resubmitting -- the thing the ledger exists to stop |

`test_an_exhausted_budget_refuses_and_never_reaches_a_provider` proves the last one
structurally: the injected provider factory fails the test if it is called at all.

### 12b. Negative check: no pass signal can produce Done or Redo

```bash
uv run pytest tests/test_checks.py -k pass_signal -v
uv run pytest tests/test_checks.py -k verdict -v
```

`response_type_for` is exhaustively parametrised over every outcome and every pass signal, and
asserts the result is always `Comment` or `AutoCheck`. The ceiling is a property of the code:
there is no configuration, prompt or model output that can express `Done` or `Redo` here.

The verdict parse **fails closed**. An empty completion, prose with no verdict line, a
`VERDICT: MAYBE`, and a verdict line that is not the first line all read as `concerns`. Failing
towards "a human should look at this" is the only safe direction, and it must not depend on the
model choosing to follow a format instruction.

### 12c. Negative check: no name reaches the model

```bash
uv run pytest tests/test_checks.py -k name -v
```

`test_no_name_reaches_the_model` puts a name in the submitted code and asserts the outbound
prompt carries `[name]` instead. The scrubber runs on the assembled prompt, not as an
instruction inside it. The hanich is identified as `Hanich: 7`.

`test_checker_notes_are_dropped_for_a_public_internet_provider` pins the other half: staff
commentary about a named individual never leaves for a public-internet provider.

### 12d. Negative check: who may call the endpoint

```bash
uv run pytest tests/test_check_api.py -v
```

| Check | Failure would mean |
|---|---|
| No token -> 401 | The endpoint is open to anything that can reach the port |
| Wrong token -> 401 | Same |
| A valid **staff session cookie** -> 401 | The wrong gate is being applied |
| The **MCP** token -> 401 | Disclosing one derived token grants the other |
| A rotated token locks out the previous one | Rotation does not rotate |

The staff-cookie case is deliberate rather than an oversight. An autocheck container is started
by Hive with no environment and no network of its own, so it holds no Hive session cookie and
cannot obtain one -- the same reason `/mcp` has no `auth_request`. `ai.conf` therefore declares
`/ai/internal/` **before** `/ai/` and without `auth_request`; nginx's longest-prefix rule sends
the callback there and leaves the staff surface gated as it was.

### 12e. Negative check: the caller cannot choose whose budget is spent

The wire payload has **no hanich field**. The hanich and the program are resolved from the
assignment id against Hive's own database (`ReadOnlyHiveDatabase.exercise_context`), because
the caller is an unprivileged container holding a token shared by every image the course
builds. An unknown assignment is refused as `unknown_assignment` and spends nothing.

### 12f. The envsubst trap, checked mechanically

`ai.conf` is an envsubst template, so every `${...}` in it must exist in **nginx's**
environment. Undefined, the placeholder reaches nginx literally, nginx refuses to start, and
Hive goes down with it. From the repository root:

```bash
python - <<'PY'
import re, pathlib
conf = pathlib.Path('hive/images/nginx/sites-enabled/ai.conf').read_text()
compose = pathlib.Path('hive/docker-compose.ai.yaml').read_text()
needed = set(re.findall(r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}', conf))
block = compose.split('  nginx:', 1)[1].split('  hive-ai:', 1)[0]
defined = set(re.findall(r'- "([A-Za-z_][A-Za-z0-9_]*)=', block))
print('missing:', sorted(needed - defined) or 'none')
PY
```

Expected: `missing: none`.

### 12g. Live verification boundary

The historical Playground handoff records a later Phase 3 check against a running
stack, but no repeatable live transcript is committed here and CI remains
deterministic. Re-run the following checks against the successor's deployment
before relying on it:

1. `nginx -T` accepts the new `/ai/internal/` location and nginx still starts.
2. `/ai/internal/check` is reachable from a container on the **default bridge** at the Docker
   bridge gateway address, which is the whole reason the route exists.
3. A hanich still gets 403 on `/ai/`, and `/ai/internal/check` still 401s without a token when
   reached through the real nginx rather than through `TestClient`.
4. The settings page renders its two new cards against a real `HIVE_SECRET_KEY`.

No model provider has been selected or called in the recorded verification, and
no provider credential was used. A real endpoint remains an explicit operational
acceptance step.
