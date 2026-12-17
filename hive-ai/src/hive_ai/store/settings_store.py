"""Staff-editable configuration: feature toggles, quotas, prompts, personas, provider.

Everything here is editable at runtime by staff. Nothing here may carry a safety property:
the invariants live in code (egress ceiling, ledger, verdict clamp), and what staff own is
tone, pedagogy and which features run at all.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from hive_ai.egress import EgressClass, EgressConfigurationError
from hive_ai.providers.base import ModelCatalog, ModelChoice, ProviderConfig
from hive_ai.store.ledger import Quota

type JsonValue = str | int | float | bool | dict[str, JsonValue] | list[JsonValue] | None

# Per-task base prompts. The task list is ours; the text is theirs.
PROMPT_TASKS = ("review", "help_reply", "tutor", "suggestion")

#: What the AI check does with Hive's assignment status when it is satisfied with the work.
#:
#: The ceiling is ``AutoCheck`` either way -- the AI can never post ``Done`` or ``Redo``. What is
#: still a real choice is whether a satisfied AI check should touch the status at all, because
#: ``AutoCheck`` is not status-neutral: ``Assignment.recalculate_status`` reads the *last*
#: non-``Comment`` response, so an ``AutoCheck`` posted here moves the assignment out of whatever
#: state it was in, and on a ``WaitForAutoChecks`` queue that advances the hanich.
#:
#: ``comment_only`` is the default because it is the option that cannot surprise anyone: the
#: feedback is delivered and no status moves, ever. ``autocheck_when_satisfied`` is the opt-in that
#: makes ``WaitForAutoChecks`` mean what staff think it means -- the AI advances work it is happy
#: with and says nothing decisive about work it is not.
PASS_SIGNALS = ("comment_only", "autocheck_when_satisfied")

DEFAULT_PASS_SIGNAL = PASS_SIGNALS[0]

DEFAULT_AUTOCHECK_TITLE = "AI review"
MAX_AUTOCHECK_TITLE_LENGTH = 120

# Nothing student-visible defaults to on. The collective preview is staff-only, requires an
# explicit click and confirmation, and remains unavailable until a provider is configured.
FEATURE_FLAGS = {
    "ai_autocheck": False,
    "help_suggestion": False,
    "collective_rubric_review": True,
}

_DEFAULT_PERSONA = """# AI Persona

Describe how feedback should sound for this program: tone, level of detail, and what counts as a
good explanation. Write it in whichever language the course uses with its students.

This text is added as a context layer to every request in this program. It cannot change any
safety limit.
"""

_DEFAULT_PROMPTS = {
    "review": "Review the submission and report findings for a human checker to edit and send.",
    "help_reply": "Draft a reply to this help thread, grounded in this course's material.",
    "tutor": "Guide the hanich with hints. Never provide the solution.",
    "suggestion": "Write one reusable suggested reply for this exercise.",
}


def _as_int(value: JsonValue, default: int) -> int:
    """Coerce a stored JSON value to int, falling back when it is not numeric."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return default
    try:
        return int(value)
    except ValueError:
        return default


@dataclass(frozen=True, slots=True)
class Persona:
    """A staff-authored markdown persona for one program."""

    program_id: int
    program_name: str
    markdown: str
    updated_at: str
    updated_by: str


class SettingsStore:
    """Read/write access to everything staff configure in /ai/."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Wrap an open state database."""
        self._connection = connection

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    def _get_mapping(self, key: str) -> dict[str, JsonValue]:
        """Return one stored JSON object, or an empty mapping when unset or malformed."""
        row = self._connection.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        if row is None:
            return {}
        decoded = json.loads(row["value"])
        if not isinstance(decoded, dict):
            return {}
        return decoded

    def _set(self, key: str, value: Mapping[str, JsonValue], actor: str) -> None:
        self._connection.execute(
            "INSERT INTO settings (key, value, updated_at, updated_by) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(key) DO UPDATE SET value = excluded.value,"
            " updated_at = excluded.updated_at, updated_by = excluded.updated_by",
            (key, json.dumps(value), self._now(), actor),
        )

    # Feature toggles -------------------------------------------------------

    def features(self) -> dict[str, bool]:
        """Return every feature flag with its conservative product default."""
        stored = self._get_mapping("features")
        return {name: bool(stored.get(name, default)) for name, default in FEATURE_FLAGS.items()}

    def set_features(self, values: dict[str, bool], actor: str) -> None:
        """Replace the feature flags with the given values."""
        known = {name: bool(values.get(name, False)) for name in FEATURE_FLAGS}
        self._set("features", known, actor)

    # Quota -----------------------------------------------------------------

    def quota(self) -> Quota:
        """Return the configured quota values."""
        stored = self._get_mapping("quota")
        default = Quota()
        return Quota(
            with_traditional_autocheck=_as_int(
                stored.get("with_traditional_autocheck"), default.with_traditional_autocheck
            ),
            without_traditional_autocheck=_as_int(
                stored.get("without_traditional_autocheck"), default.without_traditional_autocheck
            ),
            require_traditional_autocheck_pass=bool(
                stored.get("require_traditional_autocheck_pass", default.require_traditional_autocheck_pass)
            ),
        )

    def set_quota(self, quota: Quota, actor: str) -> None:
        """Store new quota values."""
        if quota.with_traditional_autocheck < 0 or quota.without_traditional_autocheck < 0:
            msg = "Quota values cannot be negative"
            raise ValueError(msg)
        self._set(
            "quota",
            {
                "with_traditional_autocheck": quota.with_traditional_autocheck,
                "without_traditional_autocheck": quota.without_traditional_autocheck,
                "require_traditional_autocheck_pass": quota.require_traditional_autocheck_pass,
            },
            actor,
        )

    # Pass signal -----------------------------------------------------------

    def pass_signal(self) -> str:
        """Return how a satisfied AI check should report itself.

        Unrecognised stored values fall back to the default rather than raising: this is read on
        the generation path, and a setting nobody can parse must not be able to stop a check.
        """
        stored = self._get_mapping("pass_signal")
        value = stored.get("value")
        if isinstance(value, str) and value in PASS_SIGNALS:
            return value
        return DEFAULT_PASS_SIGNAL

    def set_pass_signal(self, signal: str, actor: str) -> None:
        """Store how a satisfied AI check should report itself."""
        if signal not in PASS_SIGNALS:
            msg = f"Unknown pass signal {signal!r}; expected one of: {', '.join(PASS_SIGNALS)}"
            raise ValueError(msg)
        self._set("pass_signal", {"value": signal}, actor)

    # Autocheck titles ------------------------------------------------------

    def autocheck_title(self, program_id: int) -> str:
        """Return the staff-authored default title for one program."""
        value = self._get_mapping("autocheck_titles").get(str(program_id))
        return value if isinstance(value, str) and value else DEFAULT_AUTOCHECK_TITLE

    def set_autocheck_title(self, program_id: int, title: str, actor: str) -> None:
        """Set one program's title; a blank value restores the shipped default."""
        title = title.strip()
        if "\n" in title or "\r" in title:
            raise ValueError("The autocheck title must be a single line")
        if len(title) > MAX_AUTOCHECK_TITLE_LENGTH:
            raise ValueError(f"The autocheck title must be at most {MAX_AUTOCHECK_TITLE_LENGTH} characters")
        titles = self._get_mapping("autocheck_titles")
        if title:
            titles[str(program_id)] = title
        else:
            titles.pop(str(program_id), None)
        self._set("autocheck_titles", titles, actor)

    # Egress ceiling --------------------------------------------------------

    def egress_ceiling(self, default: EgressClass) -> EgressClass:
        """Return the ceiling staff have chosen, or the deployment default when unset.

        Staff own this: a course that trusts a VNet-attached Azure deployment raises it to
        ``network_attached`` and one that does not leaves it alone. What stays in code is the
        *enforcement* — a provider exceeding whatever this returns is refused — not the value.
        """
        stored = self._get_mapping("egress_ceiling")
        value = stored.get("value")
        if not isinstance(value, str):
            return default
        try:
            return EgressClass.parse(value)
        except EgressConfigurationError:
            return default

    def set_egress_ceiling(self, ceiling: EgressClass, actor: str) -> None:
        """Store the staff-chosen ceiling."""
        self._set("egress_ceiling", {"value": ceiling.wire_name}, actor)

    def allow_checkers_brief_off_cluster(self) -> bool:
        """Report whether staff notes about named students may go to an off-cluster provider.

        Separate from the ceiling, and off by default: trusting a provider with student code is
        a different decision from trusting it with staff commentary about a named individual.
        """
        stored = self._get_mapping("redaction")
        return bool(stored.get("allow_checkers_brief_off_cluster", False))

    def set_allow_checkers_brief_off_cluster(self, allowed: bool, actor: str) -> None:
        """Store the checkers_brief off-cluster decision."""
        self._set("redaction", {"allow_checkers_brief_off_cluster": allowed}, actor)

    # MCP token ------------------------------------------------------------

    def mcp_token_generation(self) -> int:
        """Return the current shared-MCP token generation, defaulting to zero."""
        return max(0, _as_int(self._get_mapping("mcp_token").get("generation"), 0))

    def rotate_mcp_token(self, actor: str) -> int:
        """Advance the token generation and return the new value."""
        generation = self.mcp_token_generation() + 1
        self._set("mcp_token", {"generation": generation}, actor)
        return generation

    # Autocheck token -------------------------------------------------------

    def autocheck_token_generation(self) -> int:
        """Return the current AI-autocheck token generation, defaulting to zero."""
        return max(0, _as_int(self._get_mapping("autocheck_token").get("generation"), 0))

    def rotate_autocheck_token(self, actor: str) -> int:
        """Advance the autocheck token generation and return the new value.

        Rotating locks out every already-built autocheck image until it is rebuilt with the new
        token, which is the intended behaviour: the token is the only thing standing between the
        default Docker bridge and a metered model call.
        """
        generation = self.autocheck_token_generation() + 1
        self._set("autocheck_token", {"generation": generation}, actor)
        return generation

    # Provider --------------------------------------------------------------

    def provider(self) -> ProviderConfig | None:
        """Return the configured provider, or None while none is selected."""
        stored = self._get_mapping("provider")
        if not stored:
            return None
        return ProviderConfig(
            kind=str(stored["kind"]),
            endpoint=str(stored["endpoint"]),
            model=str(stored["model"]),
            egress_class=EgressClass.parse(str(stored["egress_class"])),
            credential_env_var=str(stored.get("credential_env_var", "")),
            api_version=str(stored.get("api_version", "")),
        )

    def set_provider(self, config: ProviderConfig, actor: str) -> None:
        """Store the provider selection.

        The credential itself is never stored here: only the name of the environment variable
        that carries it, so a state-database backup contains no secret.
        """
        self._set(
            "provider",
            {
                "kind": config.kind,
                "endpoint": config.endpoint,
                "model": config.model,
                "egress_class": config.egress_class.wire_name,
                "credential_env_var": config.credential_env_var,
                "api_version": config.api_version,
            },
            actor,
        )

    def model_catalog(self, kind: str, endpoint: str) -> ModelCatalog | None:
        """Return the last detected catalog, but only for the endpoint it was detected against.

        Scoping it to kind and endpoint is the whole point: a list of deployments from a
        previous Azure resource offered as suggestions for a new one is worse than no list,
        because every name in it looks plausible and none of them exist.
        """
        stored = self._get_mapping("model_catalog")
        if not stored or stored.get("kind") != kind or stored.get("endpoint") != endpoint:
            return None
        models = stored.get("models")
        choices = tuple(
            ModelChoice(id=str(entry["id"]), description=str(entry.get("description", "")))
            for entry in (models if isinstance(models, list) else [])
            if isinstance(entry, dict) and entry.get("id")
        )
        versions = stored.get("api_versions")
        return ModelCatalog(
            models=choices,
            api_version=str(stored.get("api_version", "")),
            api_versions=tuple(str(version) for version in versions) if isinstance(versions, list) else (),
            note=str(stored.get("note", "")),
        )

    def set_model_catalog(self, kind: str, endpoint: str, catalog: ModelCatalog, actor: str) -> None:
        """Store what an endpoint said it serves, so the picker survives a page reload."""
        self._set(
            "model_catalog",
            {
                "kind": kind,
                "endpoint": endpoint,
                "models": [{"id": choice.id, "description": choice.description} for choice in catalog.models],
                "api_version": catalog.api_version,
                "api_versions": list(catalog.api_versions),
                "note": catalog.note,
            },
            actor,
        )

    def clear_model_catalog(self) -> None:
        """Forget the detected catalog. Cheap to rebuild, and never worth showing when stale."""
        self._connection.execute("DELETE FROM settings WHERE key = 'model_catalog'")

    def clear_provider(self) -> bool:
        """Remove the provider selection. Returns False when none was configured.

        Needed to reach a lower ceiling: lowering below the active provider is refused, so
        staff must be able to stand the provider down first.
        """
        cursor = self._connection.execute("DELETE FROM settings WHERE key = 'provider'")
        return cursor.rowcount > 0

    # Prompts ---------------------------------------------------------------

    def prompt(self, task: str) -> str:
        """Return one task's base prompt, falling back to the shipped default."""
        if task not in PROMPT_TASKS:
            msg = f"Unknown prompt task {task!r}"
            raise ValueError(msg)
        row = self._connection.execute("SELECT markdown FROM prompts WHERE task = ?", (task,)).fetchone()
        if row is None:
            return _DEFAULT_PROMPTS[task]
        return str(row["markdown"])

    def prompts(self) -> dict[str, str]:
        """Return every task's base prompt."""
        return {task: self.prompt(task) for task in PROMPT_TASKS}

    def set_prompt(self, task: str, markdown: str, actor: str) -> None:
        """Store one task's base prompt."""
        if task not in PROMPT_TASKS:
            msg = f"Unknown prompt task {task!r}"
            raise ValueError(msg)
        self._connection.execute(
            "INSERT INTO prompts (task, markdown, updated_at, updated_by) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(task) DO UPDATE SET markdown = excluded.markdown,"
            " updated_at = excluded.updated_at, updated_by = excluded.updated_by",
            (task, markdown, self._now(), actor),
        )

    # Personas --------------------------------------------------------------

    def persona(self, program_id: int, program_name: str) -> Persona:
        """Return one program's persona, creating the shipped default view if unset."""
        row = self._connection.execute(
            "SELECT * FROM personas WHERE program_id = ?",
            (program_id,),
        ).fetchone()
        if row is None:
            return Persona(
                program_id=program_id,
                program_name=program_name,
                markdown=_DEFAULT_PERSONA,
                updated_at="",
                updated_by="",
            )
        return Persona(
            program_id=int(row["program_id"]),
            program_name=str(row["program_name"]),
            markdown=str(row["markdown"]),
            updated_at=str(row["updated_at"]),
            updated_by=str(row["updated_by"]),
        )

    def set_persona(self, program_id: int, program_name: str, markdown: str, actor: str) -> None:
        """Store one program's persona."""
        self._connection.execute(
            "INSERT INTO personas (program_id, program_name, markdown, updated_at, updated_by)"
            " VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT(program_id) DO UPDATE SET program_name = excluded.program_name,"
            " markdown = excluded.markdown, updated_at = excluded.updated_at,"
            " updated_by = excluded.updated_by",
            (program_id, program_name, markdown, self._now(), actor),
        )
