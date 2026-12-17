# Test guide

## Privacy scrubber sync

`src/hive_mcp/scrub.py` is vendored verbatim in `../hive-ai/src/hive_ai/scrub.py`. Both
repositories must install offline, which rules out a git dependency or a private index, so the
copy is deliberate.

Drift is enforced, not merely documented: `tests/test_scrub_sync.py` in **both** repositories pins
the same SHA-256 digest, so changing one copy without carrying it across fails both builds.
The digest is taken over newline-normalised text, so a CRLF checkout does not fail spuriously.

- `scrub.py` — `635fcde892e025e6889ded6a7289fa4564cac20a274882698a52c6ce20079123`

Sync, then re-pin the digest in both suites:

```powershell
Copy-Item src/hive_mcp/scrub.py ../hive-ai/src/hive_ai/scrub.py
```

This guide is the reproducible evidence for Phase 0 and Phase 1. Commands are PowerShell unless noted otherwise.
No model provider, API key, or outbound student-data egress is involved in these phases.

## 1. Confirm Hive is running

```powershell
cd C:\Users\iboros\Downloads\hive-ai-stack\hive
docker compose ps
```

Expected: `hive-core`, `hive-nginx`, `hive-postgres`, and the other Hive services are `Up`; Postgres and Redis report
healthy. If the stack is stopped, run `python manage_hive.py --env dev start`.

## 2. Install the MCP environment

```powershell
cd C:\Users\iboros\Downloads\Playground\hive-ai-mcp
uv sync --group dev
```

Expected: dependency resolution completes and creates `.venv`. No Hive file is changed.

## 3. Run deterministic tests

```powershell
uv run pytest
uv run ruff check .
uv run mypy
```

Expected: unit and contract tests pass; the live integration test is skipped unless explicitly enabled. The contract
test compares the committed generated operation map with `../hive/api/core.yaml` and fails if an upstream path,
method, or filter changed.

To verify the read-only invariant directly:

```powershell
uv run pytest tests/test_client.py::test_non_get_contract_is_rejected -vv
```

Expected: pass. The client rejects a non-GET operation before any network request.

## 4. Run the live mechanical test

These credentials belong only to the local development instance. Since the real-course restore (section 8) that
instance holds production-derived data, so treat its output accordingly.

```powershell
$env:HIVE_URL='https://127.0.0.1'
$env:HIVE_USERNAME='hive_ai'
$env:HIVE_PASSWORD=Read-Host 'Password for the local hive_ai account'
$env:HIVE_VERIFY_TLS='false'
$env:HIVE_INTEGRATION='1'
uv run pytest -m integration -vv
```

Expected: `test_hanich7_progress_against_live_hive` passes. This proves JWT login, API paths, response shapes, and the
purpose-shaped summary against `dummy_db`; it does not claim the generated dummy content is pedagogically meaningful.

## 5. Inspect the actual answer

```powershell
uv run hive-progress hanich7
uv run hive-progress hanich7 --view attention --limit 10
uv run hive-progress hanich7 --view queue
```

Expected:

- The first command begins with `# Progress summary: hanich7`, includes assignment status counts, and ends with a
  warning that the signals are workflow counts—not an understanding or output-quality evaluation.
- The attention view is a compact table rather than a raw JSON dump.
- The queue view explicitly says a Hive Queue is an ordered exercise playlist, not a help waiting line.

## 5b. Inspect the feedback and competency views

These read a hanich's whole assignment history, so they issue one request per assignment. Against the local instance a
hanich with 173 assignments takes roughly two seconds.

```powershell
uv run hive-progress <username> --view competency --insecure
uv run hive-progress <username> --view competency --group-by dimension --insecure
uv run hive-progress <username> --view submissions --status Redo --insecure
uv run hive-progress <username> --view submission --assignment <id> --insecure
uv run hive-progress <username> --view report --examples 1 --insecure
```

Expected:

- The competency view states that its numbers come from rubric fields checkers filled in, not from model inference,
  and quotes the scales those numbers sit on.
- `--group-by dimension` splits areas backed by five or more scores from those seen too rarely to conclude from. The
  first table is the actionable one: on real data it separates, for example, meeting the exercise requirements from
  following code conventions.
- The submissions view is ordered weakest-scored first and yields assignment ids for the submission view.
- The submission view shows each field by name, marks staff-only fields, and inlines the source the hanich submitted.
  Files Hive no longer stores are reported as such rather than raising — restoring a database without its media volume
  leaves rows whose files 404, which is the case on this instance for roughly a fifth of attachments.
- The report view carries an explicit statement that it is staff-facing and not to be sent to the hanich unedited.

## 5c. Inspect the mentorship views

These read one user listing and answer from memory, so they return immediately.

```powershell
uv run hive-progress <hanich-username> --view mentor --insecure
uv run hive-progress <segel-username> --view mentees --insecure
uv run hive-progress admin --view mentorship --insecure
```

Expected against the restored real-course database:

- The mentor view names the assigned segel, their clearance, and the hanich's fellow mentees, and states explicitly
  that the assigned mentor is not necessarily who marks the work.
- Four hanichim have no mentor. Those are reported as a gap in Hive's records, not as an empty answer.
- The map shows 52 hanichim, 48 assigned across 12 mentors, plus staff with no mentees. One mentor carries `Admin`
  rather than `Segel` clearance, and the view reports whatever Hive holds rather than assuming.
- `autocheck` never appears as a member of staff. It holds Segel clearance but is a service account.

The distinction is visible in a full report's Standing section: for `hanich1` the assigned mentor is `yael`, while the
work was actually marked most often by `checker1` (57 responses) with `yael` third (11).

## 6. Run the MCP server

```powershell
uv run hive-ai-mcp
```

The process waits on stdio for an MCP client. Configure your MCP client to run the same command with the four
`HIVE_*` environment variables from section 4. It exposes exactly the ten staff-oriented, read-only tools documented
in `README.md`; `tests/test_server.py` fails if that surface changes without the list being updated.

## 6b. Verify the HTTP transport on the Hive host

Setup is in [deploy/README.md](deploy/README.md). Once `hive-mcp` is up, these are the checks that
matter, run from `hive`:

```powershell
docker compose ps hive-mcp
curl.exe -sk -o NUL -w "%{http_code}`n" -X POST https://127.0.0.1/mcp
curl.exe -sk -o NUL -w "%{http_code}`n" -X POST https://127.0.0.1/mcp -H "Authorization: Bearer wrong"
```

Expected: `Up (healthy)`, then `401` twice. An unauthenticated 2xx on `/mcp` is a disclosure, not a
misconfiguration — stop and fix it before going further.

With a valid token, an `initialize` call returns `serverInfo.name = "HiveMCP"`, `tools/list` returns
ten tools, and `tools/call` returns the same text the CLI produces. Verified against the restored
real-course database: a full `build_hanich_feedback_report` over 485 assignments answered in 4.2
seconds through nginx, well inside the 300s proxy timeout that exists for slower deployments.

The token guard itself is covered by `tests/test_http.py` and needs no running stack:

```powershell
uv run pytest tests/test_http.py -vv
```

That file asserts the things that would be a disclosure if wrong: no token, a wrong token, and a
malformed `Authorization` header are all refused; every path except `/healthz` is guarded; and the
server refuses to start without a token or with a short one.

## 7. Regenerate the API contract after a Hive upgrade

```powershell
uv run python scripts/generate_api_contract.py `
  --spec ..\hive\api\core.yaml `
  --output src\hive_mcp\generated\api_contract.py
uv run pytest tests/test_contract.py -vv
```

Review the generated diff before committing it. A changed method, path, or query parameter is contract drift and must
not be accepted blindly.

## 8. Real-course dump handling

The local instance now holds the restored real-course database, which is production-derived: real submissions, real
checker verdicts, real rubric scores, and `checkers_brief` notes about named individuals. The source file was
inventoried before it was opened:

```powershell
Get-FileHash -Algorithm SHA256 `
  C:\Users\iboros\Downloads\Playground\RealHiveDump\backupfile_2026-08-14.sql
```

Expected SHA-256: `7CDBCF209062B4CC7AD153AE16A02FCDFF9B289EFC1294215CE177F831CEF00C` (58,643,617 bytes).

Consequences for this repository:

- Every command in this guide now reads real student data. Never point the MCP at a public-internet model provider,
  and never raise the sidecar's egress ceiling to reach one, while this database is loaded.
- The media backup was never restored, so roughly a fifth of submitted files return 404. That is expected, and the
  submission view reports it rather than failing.
- Output-quality judgments — whether a report reads well, whether a model's use of it is any good — remain gated until
  their planned phase. What is verifiable now is mechanical: shapes, arithmetic, and whether the numbers trace back to
  a checker's own entry.
