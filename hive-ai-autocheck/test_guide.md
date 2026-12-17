# Test guide - hive-ai-autocheck

A pytest plugin that adds AI checks to an otherwise unmodified autocheck framework. Everything
here runs offline; no test reaches a model, a sidecar or a real Hive.

The framework is expected as a sibling checkout at `../autocheck-framework`; `uv` installs it
from that path. Tests that read its shipped example payloads skip with a clear message if it is
not there.

## 1. Install and run

```bash
uv sync
uv run pytest -q
```

Expected: **50 passed**.

## 2. Lint and types

```bash
uv run ruff check .
uv run mypy src
```

Expected: both clean.

`mypy` is scoped to `src`. The test suite calls functions decorated with the framework's own
`@autocheck()`, which upstream annotates as returning its *decorated function's* type rather than
a decorator's - so mypy reads a decorated test as an `AutocheckResponse` and reports it as not
callable. `decorator.py` states the correct type with a `cast` at the one place the plugin itself
is affected. Fixing it upstream would be better; the patch to the framework is deliberately
confined to one file.

## 3. What makes this a plugin rather than a fork

```bash
uv run pytest tests/test_plugin_contract.py -v
```

| Check | Failure would mean |
|---|---|
| The `pytest11` entry point is declared | Installing the package does nothing; opt-in is broken |
| The plugin imports with **no** framework env set | Merely installing the package breaks every pytest session |
| The framework still has `__test_responses` | The quota gate silently cannot tell whether deterministic tests passed |
| AI checks sort after deterministic ones | The gate is asked before there is an answer |

The second one is the regression that restructuring introduced, and it is worth understanding.
pytest loads `pytest11` entry points **before** any conftest runs. The framework's own `Settings`
has required fields and raises at import when they are unset. Importing the framework at
plugin-load time therefore made merely *installing* this package break every pytest session in an
image that had not configured the framework - the exact opposite of opt-in. `registry.py` and
`__init__.py` import the framework lazily for that reason, and the test runs a subprocess with a
scrubbed environment because this process has those variables set.

Verify the fixtures really do arrive with no flag and no conftest:

```bash
uv run pytest --fixtures | grep -A1 'fixtures defined from hive_ai_autocheck'
```

## 4. The verdict clamp

```bash
uv run pytest tests/test_clamp.py -v
```

| Check | Failure would mean |
|---|---|
| `Done` and `Redo` clamp to `Comment` | An AI check can move an assignment's status |
| `AutoCheck` and `Comment` pass through | The AI cannot say anything useful |
| Clamping preserves `segel_only` | Model output could reach a hanich |

## 5. Aggregation: a deterministic test must always win

```bash
uv run pytest tests/test_aggregation.py -v
```

The load-bearing case is `test_a_deterministic_redo_beats_an_ai_comment`. Because
`@ai_autocheck()` wraps `@autocheck()`, the clamp lands on the response *before* it is registered
- so it is per response and before the framework's `max()`. Clamping the aggregate instead would
take a real, earned `Redo` and discard it.

`test_both_sets_of_findings_reach_the_checker` pins the other half: losing the vote must not mean
losing the text.

## 6. The contract with Hive

```bash
uv run pytest tests/test_hive_contract.py -v
```

Pinned against `core/core/autocheck/checker.py` and `core/core/assignments/models.py`:

- Every response type the framework can emit is one Hive's `AssignmentResponseType` accepts.
- `Comment` is spelled exactly as `recalculate_status` filters on. That method reads the last
  *non-Comment* response, so if upstream renamed the value every AI check would silently start
  moving assignment statuses.
- `output.json` serialises exactly the keys `__save_response` reads.
- `AutocheckOutput.segel_only` defaults to **True**. Hive's own default is the opposite
  (`resp.get("segel_only", False)`), so this default is what stands between a forgotten keyword
  and a hanich reading raw model output.

### The ordering bug the `Comment` member surfaced

`test_comment_loses_to_every_real_verdict` exists because of a live upstream bug.

`ResponseType` defined `__lt__` to express how decisive each verdict is, but the framework
aggregates with `max()`, and `max()` compares with `>`. `StrEnum` inherits `str.__gt__`, so the
hand-written ordering was **never consulted**. Nothing looked wrong, because
`'AutoCheck' < 'Done' < 'Redo'` happens to hold lexicographically too.

`'Comment'` sorts after `'AutoCheck'`, which is exactly where the coincidence ends: adding it made
`max(Comment, AutoCheck)` return `Comment`, and an AI comment would have masked a deterministic
`AutoCheck`. The framework now defines all four comparisons against an explicit rank. Anyone
adding a fifth response type upstream would have hit the same trap.

## 7. The sidecar client

```bash
uv run pytest tests/test_ai_client.py -v
```

Driven against `httpx.MockTransport`, so no network and no sidecar are needed.

| Check | Failure would mean |
|---|---|
| An unreachable sidecar raises rather than returning a verdict | A restart would look like an opinion |
| A 502 raises rather than returning a verdict | Same |
| An unknown `response_type` degrades to `Comment` | A wire disagreement could move a status |
| A refusal is returned, not raised | The system saying no would read as an outage |

## 8. Against a real stack

Not automated, and **not yet done**. It needs the Hive AI sidecar running with `ai_autocheck`
switched on in `/ai/settings` and a provider selected. Build a course image
`FROM hive-autocheck:latest` with this wheel installed and `HIVE_AI_URL`/`HIVE_AI_TOKEN` baked in,
submit to a seeded exercise, and check:

1. The response appears on the assignment, visible to the hanich, authored by `autocheck`.
2. `/ai/audit` records `check.generated` with the model and egress class.
3. Submitting again is refused with `budget_exhausted` and the test is **skipped**, not failed.
4. Press **re-run autochecks**; the explicit rerun gets one fresh AI check.
5. A checker `Redo` alone does not refresh the budget.
6. With the default pass signal, the assignment's status never moves because of the AI.

Step 3 is the one to be strict about. A course whose hanichim start failing because the AI budget
ran out has the failure mode this whole design is arranged to prevent.
