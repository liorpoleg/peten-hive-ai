# hive-ai-autocheck

AI checks for Hive's autocheck framework, metered by the Hive AI sidecar.

## Hive AI stack integration

This repository is the pytest plugin of a private AI-enhancement deployment
stack built on top of Hive.
It is tested with AutoCheck Framework's `feature/hive-ai` branch and calls the
separate `hive-ai` sidecar for metered reviews. Plugin code stays here; generic
framework behavior stays in AutoCheck Framework, and deployment orchestration
stays in Hive.

This is **not a fork**. The framework stays stock; this is a separate distribution that plugs into
it through pytest's `pytest11` entry point.

## Opt-in is installation

Installing the package is the entire opt-in. There is no flag to pass, no `conftest.py` to write,
and no change to the framework's `pytest -p autocheck.plugin` entrypoint:

```dockerfile
FROM hive-autocheck:latest
COPY hive_ai_autocheck-*.whl /tmp/
RUN pip install /tmp/hive_ai_autocheck-*.whl
ENV HIVE_AI_URL=https://172.17.0.1 HIVE_AI_TOKEN=...
```

An image without the package behaves exactly as stock, because nothing in the framework refers to
this package. There is no second base image to maintain.

Hive persists every autocheck run and passes its identity into the container. The initial run is
covered by the assignment's opening quota. Pressing **re-run autochecks** creates a new trusted
run and grants exactly one additional AI check; replaying the same task does not call the model
again, and a Redo does not refresh budget.

## What it needs from the framework

One change, in `autocheck/output.py`: `ResponseType` gains a `Comment` member and its comparison
operators are defined explicitly. Both are worth having upstream regardless of AI.

`Comment` is the only status-neutral response type Hive has — `Assignment.recalculate_status`
recomputes from the last *non-Comment* response — and the framework could not express it. The
operators are a live bug fix: the framework aggregates with `max()`, `max()` compares with `>`,
and `StrEnum` inherits `str.__gt__`, so the hand-written `__lt__` was never consulted. Nothing
looked wrong because `AutoCheck < Done < Redo` also holds alphabetically. `Comment` does not.

## It cannot call a model, and that is the design

This package holds no provider, no endpoint and no API key. Its only route to a model is the Hive
AI sidecar, which spends a hanich's budget **before** it generates. There is no unmetered path for
a course author to reach by accident: quota enforcement is not a fixture you must remember to
request, it is the only door.

## What an AI check can and cannot post

`@ai_autocheck()` wraps the framework's own `@autocheck()`, so it registers into the same
aggregation and a deterministic test always outvotes it. The verdict is clamped **per response,
before** the framework's `max()`:

| The AI returns | What is registered | Effect on the assignment |
|---|---|---|
| `AutoCheck` | `AutoCheck` | May advance an exercise waiting on autochecks |
| `Comment` | `Comment` | None. Feedback is delivered, status untouched |
| `Done` | `Comment` | None |
| `Redo` | `Comment` | None |

`Done` and `Redo` clamp to `Comment` rather than to `AutoCheck`. Mapping the AI's most negative
judgement onto a type that can *advance* a hanich would turn its strongest complaint into
progress; `Comment` delivers the same text and moves nothing.

Whether a satisfied check posts `AutoCheck` or `Comment` at all is the sidecar's decision, set by
staff in `/ai/settings`. It defaults to `Comment`, so an AI check changes no status until a course
says otherwise.

## Writing one

```python
from autocheck.autocheck import AutocheckResponse, ContentDescriptor
from hive_ai_autocheck import ai_autocheck
from hive_ai_autocheck.client import AICheckResult


@ai_autocheck()
def review_the_submission(ai_review: AICheckResult) -> AutocheckResponse:
    return AutocheckResponse(
        [ContentDescriptor(ai_review.content, None)],
        ai_review.response_type,
    )
```

The `ai_review` fixture is where the money is spent. It **skips** the test rather than failing it
when the sidecar refuses — budget exhausted, the deterministic tests failed, the course has AI
checks switched off, or this image has no sidecar configured. A skipped AI check leaves the
assignment to whatever else ran, which is correct in all four cases.

Unlike `@autocheck()`, a boolean return is not accepted: `bool_to_response` maps `False` to
`Redo`, and silently clamping that would read as an AI check that failed a hanich.

## Fixtures

| Fixture | Type | Purpose | Scope |
|---|---|---|---|
| `ai_review` | `AICheckResult` | One metered AI review of this submission. Skips if refused | Session |
| `ai_check_client` | `AICheckClient` | The sidecar client. Skips if this image has no sidecar | Session |
| `ai_submission` | `str` | The hanich's form-field work as text | Session |
| `ai_submission_files` | `tuple[AICheckFile, ...]` | Raw Base64 uploads with media types, forwarded losslessly | Session |

## Submitted files

Uploads are not converted to UTF-8 in the course container. The plugin sends their original
Base64 payload and detected media type to the sidecar, which applies quota and egress policy
before a provider sees them. Student-chosen filenames are replaced with `submission` plus the
original suffix, so a filename cannot disclose a person's name while the extension remains
available for type detection.

Provider adapters use native multimodal inputs: Responses receives documents as `input_file` and
raster images as `input_image`; OpenAI-compatible chat providers receive their corresponding
`file` or `image_url` content items. Other formats are still forwarded as opaque files, allowing a
capable endpoint to accept them instead of the plugin maintaining a lossy format allowlist. A
provider that does not support a submitted format rejects that model call explicitly; the AI test
is skipped without changing assignment status, and the attachment is never silently omitted.

Inline files are validated before budget is spent. Each file and all files combined must remain
below 50 MB, matching the OpenAI direct-file-input ceiling. Hive currently exposes one attachment
per response, while the plugin-side wire contract supports multiple files for future framework
versions.

AI checks are ordered after every deterministic test in the session, because the sidecar's quota
gate asks whether the deterministic tests passed and that has no answer until they have run.

## Configuration

Hive starts autocheck containers with `containers.create(image)` — no environment, no network of
its own — so all of this is baked into the image at build time.

| Variable | Meaning |
|---|---|
| `HIVE_AI_URL` | The sidecar's base URL. Empty (the default) means this image runs no AI checks |
| `HIVE_AI_TOKEN` | The autocheck bearer token, copied from `/ai/settings` |
| `HIVE_AI_TIMEOUT_SECONDS` | Default 300. A model call is not a web request |
| `HIVE_AI_VERIFY_TLS` | Default true |
| `HIVE_AI_CA_BUNDLE` | A CA to trust instead of the system store |

Autocheck containers land on the **default bridge**, not `hive-net`, so `HIVE_AI_URL` must be
reachable from there — normally the Docker bridge gateway rather than a container name. Hive's
nginx commonly carries a self-signed certificate; baking the course's CA in with
`HIVE_AI_CA_BUNDLE` is the right answer and `HIVE_AI_VERIFY_TLS=false` is the expedient one. It is
a real downgrade: student writing crosses that connection.
