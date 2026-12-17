# Hive AI MCP

Read-only MCP tools for Hive LMS staff. The server uses Hive's JWT API and returns purpose-shaped summaries rather
than raw API payloads.

## Hive AI stack integration

This repository is the MCP component of a private AI-enhancement deployment
stack built on top of Hive.
It is checked out beside `hive`; Hive's `main` Compose overlay builds
it from `../hive-ai-mcp` and publishes it behind `/mcp`. Keep MCP implementation
and its privacy boundary here, while Hive routing and authentication integration
remain in the Hive repository.

The integration is structurally read-only: ordinary operations must be `GET` operations present in the generated
OpenAPI contract. Login and token refresh are the only permitted `POST` requests.

## Two kinds of signal

Hive holds two things that are easy to confuse, and the tools keep them apart:

- **Workflow counts** — how many assignments sit in `Redo`, how many help threads are open. Mechanical, and no
  evidence at all about understanding.
- **Rubric scores** — numeric, staff-only form fields that checkers fill in while marking, on a scale each exercise
  declares in its own words ("1 = the hanich had no direction … 4 = succeeded and understood how and why"). These are
  human judgements already recorded in Hive.

Competency reporting uses only the second. Nothing here infers, predicts, or models a skill level, and where checkers
left no score the report says so instead of producing one.

Scores are normalised onto 0–1 against each field's own `lower_limit`/`upper_limit` before being averaged, because
scales differ between exercises (1–4 and 1–6 both occur) and raw averaging would silently weight the wider scale more.
Values recorded outside their declared range — a percentage typed into a 1–4 box, which real data contains — are
excluded and counted separately rather than dragging an average upwards.

## Tools

Coarse to fine; the ladder is the point:

| Tool | Answers |
|---|---|
| `summarize_hanich_progress` | Assignment status totals and mechanical weak-spot signals by subject/module. |
| `assess_hanich_competency` | How strong is this hanich, from checker rubric scores. `group_by` selects `subject`, `module`, or `dimension`. |
| `list_hanich_submissions` | Which pieces of work to look at, weakest-scored first, filterable by subject and status. |
| `review_hanich_submission` | One submission in full: answers per field, every checker reply, autocheck history, and the source the hanich wrote. |
| `build_hanich_feedback_report` | All of the above composed into one document, with the lowest-scored submissions rendered as evidence. |
| `find_hanich_mentor` | Which segel a hanich is assigned to, and who else that segel mentors. |
| `list_segel_mentees` | Which hanichim belong to one member of staff. |
| `map_mentorship` | The whole mentor-to-hanich assignment, including hanichim with no mentor and staff with no mentees. |
| `list_hanich_assignments_needing_attention` | Compact assignment list ordered by workflow urgency. |

`group_by="dimension"` is usually the most actionable slice. Checkers rate several separate things per exercise — does
the code work, were conventions followed, was it decomposed into functions — and a hanich is commonly strong on one
and weak on another, which a single per-subject average hides.

Because most rubric dimensions are one-off questions attached to a single exercise, the competency views split areas
backed by five or more scores from those seen too rarely to conclude from, rather than presenting every row as a
finding.

## Mentor is not the same as who marks the work

`CourseUser.mentor` is the formal assignment and is what "whose hanich is this" means. Who actually marks a hanich's
work is derived separately, from the authorship of staff responses, and on real data the two routinely disagree — one
hanich's assigned mentor is only the third most frequent responder to their submissions, behind a checker who replied
five times as often. `build_hanich_feedback_report` reports both lines side by side; no tool answers one with the other.

Bots are excluded from that tally. Hive creates `api` and `autocheck` at Segel clearance in its own `service_accounts`
management command, and `autocheck` authors more assignment responses than every human combined, so leaving it in
would make it look like the most active checker in the course. Hive has no flag marking these accounts, so
`SERVICE_ACCOUNT_USERNAMES` in `staff.py` is a name list — a deployment that adds another bot should add it there.

## Identity

Hanichim are referred to by their numeric course number — `hanich #7`. Their names, usernames,
emails and avatars never reach a caller. The MCP retains the course number only to resolve a
request to the internal Hive user id, which remains server-side; `USER_FIELDS` in `client.py`
drops the remaining identity fields by allowlist.

Segel are shown as a given name and an id — `Tamar (staff 12)` — because mapping hanichim to their
segel is core functionality and a bare id forces the reader back into Hive's UI. Surnames, usernames
and emails are not exposed for staff either; the surname is recorded only so the outbound scrubber
can remove it from free text.

Free text (`checkers_brief`, comments, rubric descriptions, help titles, file names, archive member
paths) passes through `scrub()` at a single choke point in `server.py`. It removes staff names --
the ones Hive still sends at clearance 2 -- from that text. It does not attempt to catch hanich
names generically: segel and students are trusted not to write a hanich's name into a field a
checker can see. The trade-off is documented in `scrub.py`. `tests/test_no_pii.py` is the gate for
what the scrubber does cover: it plants staff names in every free-text field and asserts that none
of them survive.

## Output is staff-facing

Reports deliberately include staff-only (`segel_only`) rubric fields and scale definitions, the exercise's staff brief,
and `checkers_brief` — free-text staff commentary about the selected hanich. They are written for staff and must not be
passed to a hanich unedited. `review_hanich_submission` also fetches the hanich's submitted source files; pass
`include_files=False` to name attachments without retrieving them.

## Configuration

Configuration is environment-only; secrets are never committed.

| Variable | Required | Meaning |
|---|---:|---|
| `HIVE_URL` | yes | Hive origin, for example `https://127.0.0.1` |
| `HIVE_SECRET_KEY` | yes | Derives the Checker service password and default bearer token |
| `HIVE_MCP_TOKEN` | no | External bearer-token override; otherwise derived from `HIVE_SECRET_KEY` |
| `HIVE_VERIFY_TLS` | no | Defaults to `true`; use `false` only for the local self-signed dev certificate |
| `HIVE_TIMEOUT_SECONDS` | no | HTTP timeout, default `30` |

Run `uv sync`, then `uv run hive-ai-mcp`. See [test_guide.md](test_guide.md) for reproducible verification.

## Transports

`stdio` is the default: the client launches its own copy of the server, which needs Python, `uv`,
and the service-account credentials on that machine.

Set `HIVE_MCP_TRANSPORT=http` and the same process serves Streamable HTTP instead, so staff need
only a URL and a token. That is how it is meant to run on the Hive host —
see [deploy/README.md](deploy/README.md) for the compose overlay, the nginx route, and setup.

| Variable | Default | Meaning |
|---|---|---|
| `HIVE_MCP_TRANSPORT` | `stdio` | `stdio` or `http` |
| `HIVE_MCP_TOKEN` | — | Required for `http`; minimum 32 characters |
| `HIVE_MCP_HOST` / `HIVE_MCP_PORT` | `127.0.0.1` / `8000` | Where to listen |
| `HIVE_MCP_PATH` | `/mcp` | Endpoint path |
| `HIVE_MCP_ALLOWED_HOSTS` | unset | Enables DNS-rebinding protection when set |

Over HTTP the server holds one Segel-clearance credential and answers anyone presenting the shared
token, so the token authenticates the *deployment* rather than the person; Hive's audit trail cannot
tell two holders apart. It refuses to start without one, and only `/healthz` is exempt.
