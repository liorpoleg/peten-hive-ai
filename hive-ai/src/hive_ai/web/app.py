"""The staff configuration surface at /ai/.

Routes are declared with the /ai prefix rather than relying on a stripped prefix, because
nginx forwards the original URI unchanged. Every link the sidecar renders is then already
correct with no base-path juggling.

nginx gates this surface on Clearance.Segel before a request arrives. The clearance check here
is deliberate defence in depth: the sidecar refuses a non-staff caller even if it is ever
reached directly on the compose network.
"""

from __future__ import annotations

import base64
import binascii
import mimetypes
import secrets
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal, Self

import httpx
from fastapi import Cookie, Depends, FastAPI, Form, Header, HTTPException, Request, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator, model_validator

from hive_ai import collective, gitlab
from hive_ai.autocheck_token import AutocheckRunClaims, AutocheckRunTokenError, verify_autocheck_run_token
from hive_ai.checks import review
from hive_ai.config import ConfigurationError, Settings, autocheck_bearer_token, mcp_bearer_token
from hive_ai.egress import EgressCeilingExceededError, EgressClass, EgressConfigurationError, RedactionPolicy
from hive_ai.help import draft as help_draft
from hive_ai.hive.help_client import HelpContextError, HiveHelpClient
from hive_ai.hive.identity import ActingUser, IdentityError, IdentityResolver
from hive_ai.hive.readonly_db import (
    AUTOCHECK_RUN_TRIGGER_INITIAL,
    AUTOCHECK_RUN_TRIGGER_MANUAL,
    Program,
    ReadOnlyHiveDatabase,
)
from hive_ai.ingest.poller import AssignmentPoller
from hive_ai.providers.base import (
    GenerationFile,
    ModelCatalog,
    ProviderConfig,
    ProviderConfigurationError,
    ProviderDiscoveryError,
)
from hive_ai.providers.registry import KINDS, build_provider, discover_models
from hive_ai.store import db
from hive_ai.store.audit import AuditLog, FeedbackStore
from hive_ai.store.collective_reviews import CollectiveReviewStore, StoredCollectivePreview
from hive_ai.store.help_drafts import STATUS_PENDING, STATUS_READY, HelpReplyDraftStore
from hive_ai.store.ledger import Ledger, Quota
from hive_ai.store.settings_store import (
    MAX_AUTOCHECK_TITLE_LENGTH,
    PASS_SIGNALS,
    PROMPT_TASKS,
    SettingsStore,
)
from hive_ai.web import formatting
from hive_ai.web.labels import EGRESS_LABELS, FEATURE_LABELS, PASS_SIGNAL_LABELS, PROMPT_LABELS

TEMPLATES_DIRECTORY = Path(__file__).parent / "templates"
STATIC_DIRECTORY = Path(__file__).parent / "static"
TEMPLATES = Jinja2Templates(directory=str(TEMPLATES_DIRECTORY))
TEMPLATES.env.filters["when"] = formatting.when

# Slim base images often ship a mimetypes database with no font entries, which makes the
# vendored faces go out as application/octet-stream. Browsers still render them, but the
# correct type keeps compression and caching intermediaries behaving sensibly.
mimetypes.add_type("font/woff2", ".woff2")

SETTINGS_URL = "/ai/settings"

# OpenAI's direct file-input contract accepts files below 50 MB and applies the same ceiling to
# all files in one request. Keeping the neutral sidecar boundary at that ceiling prevents a
# course container from spending a ledger entry on a provider request known to be too large.
MAX_INLINE_FILE_BYTES = 50 * 1024 * 1024
MAX_INLINE_FILES = 8
MAX_BASE64_CHARACTERS = ((MAX_INLINE_FILE_BYTES + 2) // 3) * 4


class ProviderForm(BaseModel):
    """The provider selection form.

    A model rather than a handful of loose form parameters, so the fields stay named together
    with the template that renders them.
    """

    kind: str
    endpoint: str
    model: str
    egress_class: str
    credential_env_var: str = ""
    api_version: str = ""


class FeatureForm(BaseModel):
    """The feature toggles shown on the staff settings page."""

    ai_autocheck: bool = False
    help_suggestion: bool = False
    collective_rubric_review: bool = False


class QuotaForm(BaseModel):
    """The staff-configurable quota values."""

    with_traditional_autocheck: int
    without_traditional_autocheck: int
    require_traditional_autocheck_pass: bool = False


class CollectivePreviewRequest(BaseModel):
    """The only browser-controlled inputs to cohort generation."""

    exercise_id: int = Field(gt=0)
    relative_weight: int = Field(ge=0, le=100)


class CollectiveApplyRequest(BaseModel):
    """Identify one already generated, server-stored preview."""

    preview_id: str = Field(min_length=16, max_length=200)


@dataclass
class Services:
    """Everything a request handler needs, assembled once at startup."""

    settings: Settings
    connection: sqlite3.Connection
    identity: IdentityResolver
    database: ReadOnlyHiveDatabase | None
    #: Injected by tests so the GitLab path runs without a network; None in production.
    gitlab_transport: httpx.BaseTransport | None = None

    def gitlab_client(self) -> gitlab.GitLabClient | None:
        """Return a GitLab client, or None when this deployment has not configured GitLab."""
        if not self.settings.gitlab_url or not self.settings.gitlab_token:
            return None
        return gitlab.GitLabClient(
            gitlab.GitLabSettings(
                url=self.settings.gitlab_url,
                token=self.settings.gitlab_token,
                verify=self.settings.gitlab_verify,
            ),
            transport=self.gitlab_transport,
        )

    @property
    def store(self) -> SettingsStore:
        """Return the staff configuration store."""
        return SettingsStore(self.connection)

    @property
    def audit(self) -> AuditLog:
        """Return the audit log."""
        return AuditLog(self.connection)

    @property
    def feedback(self) -> FeedbackStore:
        """Return the unhelpful-flag store."""
        return FeedbackStore(self.connection)

    @property
    def ledger(self) -> Ledger:
        """Return the budget ledger."""
        return Ledger(self.connection)

    @property
    def help_drafts(self) -> HelpReplyDraftStore:
        """Return the durable cache for human-reviewed help drafts."""
        return HelpReplyDraftStore(self.connection)

    @property
    def collective_reviews(self) -> CollectiveReviewStore:
        """Return the durable collective-preview cache and apply journal."""
        return CollectiveReviewStore(self.connection)

    def egress_ceiling(self) -> EgressClass:
        """Return the ceiling actually in force: the staff choice, or the deployment default.

        Every enforcement path reads this rather than the environment, so a ceiling staff
        lowered takes effect immediately instead of at the next restart.
        """
        return self.store.egress_ceiling(self.settings.default_egress_ceiling)

    def redaction_policy(self) -> RedactionPolicy:
        """Return the redaction policy for the provider in force."""
        provider = self.store.provider()
        return RedactionPolicy.for_egress(
            provider.egress_class if provider else self.egress_ceiling(),
            allow_checkers_brief_off_cluster=self.store.allow_checkers_brief_off_cluster(),
        )

    def programs(self) -> list[Program]:
        """List programs from Hive, or none when the database is unreachable.

        The configuration surface degrades rather than failing: staff can still read and edit
        everything the sidecar itself owns while Hive's database is unreachable.
        """
        if self.database is None:
            return []
        try:
            return self.database.programs()
        except Exception:
            return []


def build_services(settings: Settings) -> Services:
    """Assemble the services a running sidecar needs."""
    connection = db.connect(settings.state_database_path)
    database = ReadOnlyHiveDatabase(settings.readonly_database_url) if settings.readonly_database_url else None
    return Services(
        settings=settings,
        connection=connection,
        identity=IdentityResolver(settings.core_base_url),
        database=database,
    )


def _services_of(request: Request) -> Services:
    services: Services = request.app.state.services
    return services


def _current_user(request: Request, token: Annotated[str | None, Cookie()] = None) -> ActingUser:
    """Resolve the acting staff member, or refuse the request."""
    services = _services_of(request)
    try:
        user = services.identity.resolve(token or "")
    except IdentityError as error:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(error)) from error
    if not user.is_segel:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This surface is staff-only")
    return user


StaffUser = Annotated[ActingUser, Depends(_current_user)]


def _current_checker(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
) -> ActingUser:
    """Resolve a bearer-authenticated checker for the JSON drafting API."""
    token = (authorization or "").removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "A Hive bearer token is required")
    services = _services_of(request)
    try:
        user = services.identity.resolve(token)
    except IdentityError as error:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(error)) from error
    if not user.is_checker:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This API is checker-only")
    return user


CheckerUser = Annotated[ActingUser, Depends(_current_checker)]


def _current_segel_api(user: CheckerUser) -> ActingUser:
    """Require Segel clearance on a bearer-authenticated JSON request."""
    if not user.is_segel:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This API is staff-only")
    return user


SegelApiUser = Annotated[ActingUser, Depends(_current_segel_api)]


class HelpReplyRequest(BaseModel):
    """The intentionally tiny browser request for a server-resolved help thread."""

    help_id: int = Field(gt=0)


def _api_error(status_code: int, code: str, message: str) -> JSONResponse:
    """Return the error envelope understood by Hive's existing fetcher."""
    return JSONResponse(
        status_code=status_code,
        content={"errors": [{"code": code, "detail": message}]},
    )


def _help_refusal(  # noqa: PLR0913, PLR0917 - an audit entry's safe identity is explicit
    services: Services,
    user: ActingUser,
    help_id: int,
    status_code: int,
    code: str,
    message: str,
) -> JSONResponse:
    """Audit a safe refusal without retaining any help-thread content."""
    services.audit.record(
        actor=user.username,
        action="help_reply.refused",
        subject=f"help:{help_id}",
        detail=code,
    )
    return _api_error(status_code, code, message)


def _render(request: Request, template: str, user: ActingUser, **context: object) -> HTMLResponse:
    services = _services_of(request)
    settings = services.settings
    ceiling = services.egress_ceiling()
    return TEMPLATES.TemplateResponse(
        request=request,
        name=template,
        context={
            "user": user,
            "ceiling": ceiling,
            "ceiling_locked": settings.egress_ceiling_locked,
            "features": services.store.features(),
            # Names for the stored keys. Every page that shows a feature or a ceiling wants
            # these, so they are resolved once here rather than remembered per route.
            "feature_labels": FEATURE_LABELS,
            "egress_labels": EGRESS_LABELS,
            "egress_label": EGRESS_LABELS[ceiling.wire_name],
            "time_zone": settings.time_zone,
            # The tab the request landed on, so the nav can mark it current. Taken from the
            # path rather than passed by each handler, which would drift the moment a route
            # is added.
            "active_tab": _active_tab(request.url.path),
            # Hive's branding, so a rebranded Hive rebrands this surface with it.
            "site_title": settings.site_title,
            "logo_filename": settings.logo_filename,
            "brand_color": settings.brand_color,
            "brand_color_dark": settings.brand_color_dark,
            "secondary_color": settings.secondary_color,
            "appbar_color": settings.appbar_color,
            **context,
        },
    )


#: Section roots, longest first, so /ai/personas/2 marks Personas rather than Overview.
_TABS = ("/ai/personas", "/ai/prompts", "/ai/settings", "/ai/mcp", "/ai/audit")


def _active_tab(path: str) -> str:
    """Return the nav tab that owns a path."""
    return next((tab for tab in _TABS if path.startswith(tab)), "/ai/")


def _redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url=url, status_code=status.HTTP_303_SEE_OTHER)


def _register_overview_routes(app: FastAPI) -> None:
    @app.get("/ai/healthz")
    def healthz(request: Request) -> dict[str, object]:
        """Report liveness without requiring a session, for compose health checks."""
        services = _services_of(request)
        return {
            "status": "ok",
            "egress_ceiling": services.egress_ceiling().wire_name,
            "egress_ceiling_locked": services.settings.egress_ceiling_locked,
            "database_reachable": services.database.check() if services.database else False,
        }

    @app.get("/ai/", response_class=HTMLResponse)
    def dashboard(request: Request, user: StaffUser) -> HTMLResponse:
        """Show the sidecar's state: features, provider, egress, ingest and budget."""
        services = _services_of(request)
        poller = AssignmentPoller(services.connection, services.database) if services.database else None
        return _render(
            request,
            "dashboard.html",
            user,
            provider=services.store.provider(),
            quota=services.store.quota(),
            ingest=poller.status() if poller else None,
            audit_count=services.audit.count(),
            unhelpful_count=services.feedback.unhelpful_count(),
            redaction=services.redaction_policy(),
            programs=services.programs(),
        )


def _register_prompt_routes(app: FastAPI) -> None:
    @app.get("/ai/personas", response_class=HTMLResponse)
    def list_personas(request: Request, user: StaffUser) -> HTMLResponse:
        """List programs and their AI personas."""
        services = _services_of(request)
        programs = services.programs()
        personas = [services.store.persona(program.id, program.name) for program in programs]
        return _render(request, "personas.html", user, personas=personas, programs=programs)

    @app.get("/ai/personas/{program_id}", response_class=HTMLResponse)
    def edit_persona(request: Request, user: StaffUser, program_id: int) -> HTMLResponse:
        """Edit one program's markdown persona."""
        services = _services_of(request)
        programs = {program.id: program for program in services.programs()}
        program = programs.get(program_id)
        if program is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No such program")
        return _render(request, "persona_edit.html", user, persona=services.store.persona(program.id, program.name))

    @app.post("/ai/personas/{program_id}")
    def save_persona(
        request: Request,
        user: StaffUser,
        program_id: int,
        program_name: Annotated[str, Form()],
        markdown: Annotated[str, Form()],
    ) -> RedirectResponse:
        """Save one program's persona and record who changed it."""
        services = _services_of(request)
        services.store.set_persona(program_id, program_name, markdown, user.username)
        services.audit.record(
            actor=user.username,
            action="persona.updated",
            subject=f"program:{program_id}",
            detail=f"{len(markdown)} characters",
        )
        return _redirect("/ai/personas")

    @app.get("/ai/prompts", response_class=HTMLResponse)
    def list_prompts(request: Request, user: StaffUser) -> HTMLResponse:
        """Edit the per-task base prompts."""
        services = _services_of(request)
        return _render(
            request,
            "prompts.html",
            user,
            prompts=services.store.prompts(),
            tasks=PROMPT_TASKS,
            prompt_labels=PROMPT_LABELS,
        )

    @app.post("/ai/prompts/{task}")
    def save_prompt(
        request: Request,
        user: StaffUser,
        task: str,
        markdown: Annotated[str, Form()],
    ) -> RedirectResponse:
        """Save one task's base prompt."""
        services = _services_of(request)
        try:
            services.store.set_prompt(task, markdown, user.username)
        except ValueError as error:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
        services.audit.record(
            actor=user.username,
            action="prompt.updated",
            subject=f"task:{task}",
            detail=f"{len(markdown)} characters",
        )
        return _redirect("/ai/prompts")


def _provider_fields(provider: ProviderConfig | None, form: ProviderForm | None) -> ProviderForm:
    """Decide what the provider form shows.

    What staff last typed wins over what is stored, so a detection round trip does not throw
    away a half-filled form and make them type the endpoint again.
    """
    if form is not None:
        return form
    if provider is None:
        return ProviderForm(kind=KINDS[0], endpoint="", model="", egress_class=EgressClass.IN_CLUSTER.wire_name)
    return ProviderForm(
        kind=provider.kind,
        endpoint=provider.endpoint,
        model=provider.model,
        egress_class=provider.egress_class.wire_name,
        credential_env_var=provider.credential_env_var,
        api_version=provider.api_version,
    )


def _autocheck_token_or_blank(services: Services) -> str:
    """Return the autocheck token, or nothing when the deployment has no secret to derive it from.

    The settings page is where staff configure the egress ceiling and the provider, so it must not
    become unreachable because one card on it cannot be filled in. A deployment that never passed
    ``HIVE_SECRET_KEY`` through simply has no autocheck token yet, and the card says so.
    """
    try:
        return autocheck_bearer_token(
            services.settings.hive_secret_key,
            services.store.autocheck_token_generation(),
        )
    except ConfigurationError:
        return ""


def _settings_page(
    request: Request,
    user: ActingUser,
    *,
    error: str = "",
    form: ProviderForm | None = None,
    catalog: ModelCatalog | None = None,
) -> HTMLResponse:
    """Render the settings page.

    Shared by the GET and by the detect POST, which answers with the page itself rather than a
    redirect so the detected list appears against the very fields it was detected from.
    """
    services = _services_of(request)
    provider = services.store.provider()
    fields = _provider_fields(provider, form)
    programs = services.programs()
    return _render(
        request,
        "settings.html",
        user,
        quota=services.store.quota(),
        provider=provider,
        provider_fields=fields,
        catalog=catalog if catalog is not None else services.store.model_catalog(fields.kind, fields.endpoint),
        provider_kinds=KINDS,
        egress_classes=list(EgressClass),
        allow_checkers_brief=services.store.allow_checkers_brief_off_cluster(),
        pass_signal=services.store.pass_signal(),
        pass_signals=PASS_SIGNALS,
        pass_signal_labels=PASS_SIGNAL_LABELS,
        autocheck_token=_autocheck_token_or_blank(services),
        autocheck_token_generation=services.store.autocheck_token_generation(),
        programs=programs,
        autocheck_titles={program.id: services.store.autocheck_title(program.id) for program in programs},
        max_autocheck_title_length=MAX_AUTOCHECK_TITLE_LENGTH,
        error=error,
    )


def _register_autocheck_title_route(app: FastAPI) -> None:
    @app.post("/ai/settings/autocheck-title")
    def save_autocheck_title(
        request: Request,
        user: StaffUser,
        program_id: Annotated[int, Form()],
        title: Annotated[str, Form()] = "",
    ) -> RedirectResponse:
        """Set the heading used by the built-in AI autocheck for one trusted Hive program."""
        services = _services_of(request)
        program = next((candidate for candidate in services.programs() if candidate.id == program_id), None)
        if program is None:
            return _redirect(f"{SETTINGS_URL}?error=Unknown Hive program {program_id}")
        try:
            services.store.set_autocheck_title(program.id, title, user.username)
        except ValueError as error:
            return _redirect(f"{SETTINGS_URL}?error={error}")
        effective_title = services.store.autocheck_title(program.id)
        services.audit.record(
            actor=user.username,
            action="settings.autocheck_title_changed",
            subject=f"program {program.id}",
            detail=f"{program.name}: {effective_title}",
        )
        return _redirect(SETTINGS_URL)


def _register_settings_routes(app: FastAPI) -> None:
    @app.get("/ai/settings", response_class=HTMLResponse)
    def settings_page(request: Request, user: StaffUser) -> HTMLResponse:
        """Show feature toggles, quotas and the provider selection."""
        return _settings_page(request, user, error=request.query_params.get("error", ""))

    @app.post("/ai/settings/egress")
    def save_egress_ceiling(
        request: Request,
        user: StaffUser,
        egress_ceiling: Annotated[str, Form()],
        allow_checkers_brief_off_cluster: Annotated[bool, Form()] = False,
    ) -> RedirectResponse:
        """Set how far student data may travel.

        This is the most consequential setting in the sidecar, so it is staff-owned rather than
        baked into the deployment: a course that trusts a VNet-attached Azure endpoint says so
        here. What remains in code is enforcement — providers are still checked against
        whatever ceiling is in force, and the check reads this value on every use.

        Lowering the ceiling below the active provider is refused rather than silently
        discarding the provider, so staff are told what to change instead of losing config.
        """
        services = _services_of(request)
        if services.settings.egress_ceiling_locked:
            services.audit.record(
                actor=user.username,
                action="egress_ceiling.refused",
                subject="course",
                detail="the deployment locks the egress ceiling",
            )
            return _redirect(f"{SETTINGS_URL}?error=This deployment locks the egress ceiling.")

        try:
            ceiling = EgressClass.parse(egress_ceiling)
        except EgressConfigurationError as error:
            return _redirect(f"{SETTINGS_URL}?error={error}")

        provider = services.store.provider()
        if provider is not None and provider.egress_class > ceiling:
            detail = (
                f"the configured provider is {provider.egress_class.wire_name!r}, which exceeds "
                f"{ceiling.wire_name!r}; change the provider first"
            )
            services.audit.record(
                actor=user.username,
                action="egress_ceiling.refused",
                subject="course",
                detail=detail,
            )
            return _redirect(f"{SETTINGS_URL}?error={detail}")

        previous = services.egress_ceiling()
        services.store.set_egress_ceiling(ceiling, user.username)
        services.store.set_allow_checkers_brief_off_cluster(allow_checkers_brief_off_cluster, user.username)
        services.audit.record(
            actor=user.username,
            action="egress_ceiling.changed",
            subject="course",
            detail=(
                f"{previous.wire_name} -> {ceiling.wire_name}; "
                f"checkers_brief off-cluster: {allow_checkers_brief_off_cluster}"
            ),
            egress_class=ceiling,
        )
        return _redirect(SETTINGS_URL)

    @app.post("/ai/settings/pass-signal")
    def save_pass_signal(
        request: Request,
        user: StaffUser,
        pass_signal: Annotated[str, Form()],
    ) -> RedirectResponse:
        """Choose whether a satisfied AI check advances the assignment or stays status-neutral.

        The ceiling itself is not on this form and cannot be: no value here can produce a Done or
        a Redo, because :func:`hive_ai.checks.review.response_type_for` cannot return one.
        """
        services = _services_of(request)
        try:
            services.store.set_pass_signal(pass_signal, user.username)
        except ValueError as error:
            return _redirect(f"{SETTINGS_URL}?error={error}")
        services.audit.record(
            actor=user.username,
            action="settings.pass_signal_changed",
            subject="ai_autocheck",
            detail=pass_signal,
        )
        return _redirect(SETTINGS_URL)

    @app.post("/ai/settings/autocheck-token/rotate")
    def rotate_autocheck_token(request: Request, user: StaffUser) -> RedirectResponse:
        """Invalidate every autocheck image already built, and issue the next token."""
        services = _services_of(request)
        generation = services.store.rotate_autocheck_token(user.username)
        services.audit.record(
            actor=user.username,
            action="autocheck.token_rotated",
            subject="ai_autocheck",
            detail=f"generation {generation}",
        )
        return _redirect(SETTINGS_URL)

    @app.post("/ai/settings/features")
    def save_features(request: Request, user: StaffUser, form: Annotated[FeatureForm, Form()]) -> RedirectResponse:
        """Save the feature toggles."""
        services = _services_of(request)
        values = form.model_dump()
        services.store.set_features(values, user.username)
        enabled = ", ".join(sorted(name for name, on in values.items() if on)) or "none"
        services.audit.record(
            actor=user.username,
            action="features.updated",
            subject="course",
            detail=f"enabled: {enabled}",
        )
        return _redirect(SETTINGS_URL)

    @app.post("/ai/settings/quota")
    def save_quota(request: Request, user: StaffUser, form: Annotated[QuotaForm, Form()]) -> RedirectResponse:
        """Save the quota values."""
        services = _services_of(request)
        quota = Quota(
            with_traditional_autocheck=form.with_traditional_autocheck,
            without_traditional_autocheck=form.without_traditional_autocheck,
            require_traditional_autocheck_pass=form.require_traditional_autocheck_pass,
        )
        try:
            services.store.set_quota(quota, user.username)
        except ValueError as error:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
        services.audit.record(
            actor=user.username,
            action="quota.updated",
            subject="course",
            detail=(
                f"with autocheck: {quota.with_traditional_autocheck}, "
                f"without: {quota.without_traditional_autocheck}, "
                f"gated on pass: {quota.require_traditional_autocheck_pass}"
            ),
        )
        return _redirect(SETTINGS_URL)


def _register_provider_routes(app: FastAPI) -> None:
    @app.post("/ai/settings/provider/detect", response_class=HTMLResponse)
    def detect_models(request: Request, user: StaffUser, form: Annotated[ProviderForm, Form()]) -> HTMLResponse:
        """Ask the endpoint what it serves, and fill the model picker from the answer.

        The tedious half of standing a provider up is transcription: a deployment name someone
        else chose in a portal, and an api-version that has to match to the day. Both are
        things the endpoint already knows, so this asks it rather than asking staff.

        Nothing is committed. The provider is not stored, no quota moves, and no generation
        happens — but the request does reach the endpoint, so it goes through the same egress
        gate as any other call and is refused above the ceiling exactly like a saved provider
        would be.
        """
        services = _services_of(request)
        try:
            config = ProviderConfig(
                kind=form.kind,
                endpoint=form.endpoint,
                model=form.model,
                egress_class=EgressClass.parse(form.egress_class),
                credential_env_var=form.credential_env_var,
                api_version=form.api_version,
            )
            catalog = discover_models(config, services.egress_ceiling())
        except (
            EgressCeilingExceededError,
            EgressConfigurationError,
            ProviderConfigurationError,
            ProviderDiscoveryError,
        ) as error:
            services.audit.record(
                actor=user.username,
                action="provider.detection_failed",
                subject=f"{form.kind}:{form.endpoint}",
                detail=str(error),
            )
            return _settings_page(request, user, error=str(error), form=form)

        services.store.set_model_catalog(config.kind, config.endpoint, catalog, user.username)
        services.audit.record(
            actor=user.username,
            action="provider.detected",
            subject=f"{config.kind}:{config.endpoint}",
            detail=f"{len(catalog.models)} model(s); api-version {catalog.api_version or 'not applicable'}",
            egress_class=config.egress_class,
        )
        # The detected version is filled in only where staff left the field empty: an explicit
        # choice is theirs to keep, even when the endpoint offers a newer one.
        filled = form.model_copy(update={"api_version": form.api_version or catalog.api_version})
        return _settings_page(request, user, form=filled, catalog=catalog)

    @app.post("/ai/settings/provider/clear")
    def clear_provider(request: Request, user: StaffUser) -> RedirectResponse:
        """Stand the provider down, leaving the sidecar unable to call any model."""
        services = _services_of(request)
        services.store.clear_model_catalog()
        if services.store.clear_provider():
            services.audit.record(
                actor=user.username,
                action="provider.cleared",
                subject="course",
                detail="no provider is configured; no model call is possible",
            )
        return _redirect(SETTINGS_URL)

    @app.post("/ai/settings/provider")
    def save_provider(request: Request, user: StaffUser, form: Annotated[ProviderForm, Form()]) -> RedirectResponse:
        """Select a provider, refusing anything that exceeds the course egress ceiling.

        The refusal happens here, in code, before the configuration is stored: a provider that
        would carry student writing further than the course permits is never persisted, so it
        cannot be activated later by a restart.
        """
        services = _services_of(request)
        try:
            config = ProviderConfig(
                kind=form.kind,
                endpoint=form.endpoint,
                model=form.model,
                egress_class=EgressClass.parse(form.egress_class),
                credential_env_var=form.credential_env_var,
                api_version=form.api_version,
            )
            build_provider(config, services.egress_ceiling())
        except (EgressCeilingExceededError, EgressConfigurationError, ProviderConfigurationError) as error:
            services.audit.record(
                actor=user.username,
                action="provider.refused",
                subject=f"{form.kind}:{form.endpoint}",
                detail=str(error),
            )
            return _redirect(f"{SETTINGS_URL}?error={error}")
        services.store.set_provider(config, user.username)
        services.audit.record(
            actor=user.username,
            action="provider.selected",
            subject=f"{config.kind}:{config.model}",
            detail=f"endpoint {config.endpoint}",
            egress_class=config.egress_class,
        )
        return _redirect(SETTINGS_URL)


def _register_audit_routes(app: FastAPI) -> None:
    @app.get("/ai/audit", response_class=HTMLResponse)
    def audit_page(request: Request, user: StaffUser) -> HTMLResponse:
        """Show the audit log and the unhelpful flags."""
        services = _services_of(request)
        return _render(
            request,
            "audit.html",
            user,
            entries=services.audit.recent(200),
            flags=services.feedback.recent(50),
        )

    @app.post("/ai/feedback")
    def save_feedback(
        request: Request,
        user: StaffUser,
        output_ref: Annotated[str, Form()],
        note: Annotated[str, Form()] = "",
        helpful: Annotated[bool, Form()] = False,
    ) -> RedirectResponse:
        """Flag one AI output as helpful or unhelpful.

        Deliberately not a regenerate button: re-rolling the same input rarely produces a
        better answer, and the flag produces the dataset that improves the prompt instead.
        """
        services = _services_of(request)
        services.feedback.flag(output_ref=output_ref, helpful=helpful, note=note, actor=user.username)
        services.audit.record(
            actor=user.username,
            action="feedback.flagged",
            subject=output_ref,
            detail="helpful" if helpful else "unhelpful",
        )
        return _redirect("/ai/audit")


def _register_mcp_routes(app: FastAPI) -> None:
    @app.get("/ai/mcp", response_class=HTMLResponse)
    def mcp_page(request: Request, user: StaffUser) -> HTMLResponse:
        """Show the shared MCP configuration without storing another secret."""
        services = _services_of(request)
        generation = services.store.mcp_token_generation()
        token = mcp_bearer_token(services.settings.hive_secret_key, generation)
        # The browser reaches this service through nginx over HTTPS, while the sidecar
        # itself receives plain HTTP on the private Compose network. Building the client
        # URL from request.base_url can therefore emit http:// and make Codex follow an
        # HTTP-to-HTTPS redirect, which its MCP transport correctly rejects. The configured
        # public URL is the deployment's source of truth and already includes /ai.
        public_ai_url = services.settings.public_base_url.rstrip("/")
        if public_ai_url.startswith(("https://", "http://")):
            endpoint = f"{public_ai_url.removesuffix('/ai').rstrip('/')}/mcp"
        else:
            endpoint = f"{str(request.base_url).rstrip('/')}/mcp"
        return _render(request, "mcp.html", user, endpoint=endpoint, token=token, generation=generation)

    @app.post("/ai/mcp/rotate")
    def rotate_mcp_token(request: Request, user: StaffUser) -> RedirectResponse:
        """Rotate the shared MCP credential without restarting either sidecar."""
        services = _services_of(request)
        generation = services.store.rotate_mcp_token(user.username)
        token = mcp_bearer_token(services.settings.hive_secret_key, generation)
        path = Path(services.settings.state_path) / "mcp_token"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(token + "\n", encoding="utf-8")
        path.chmod(0o644)
        services.audit.record(
            actor=user.username,
            action="mcp.token_rotated",
            subject="hive_mcp",
            detail=f"generation {generation}",
        )
        return _redirect("/ai/mcp")


class CheckFileBody(BaseModel):
    """One inline file from an autocheck container, validated before any budget is spent."""

    filename: str = Field(min_length=1, max_length=255)
    media_type: str = Field(
        min_length=3,
        max_length=127,
        pattern=r"^[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+$",
    )
    data_base64: str = Field(min_length=1, max_length=MAX_BASE64_CHARACTERS)

    @field_validator("filename")
    @classmethod
    def anonymize_filename(cls, value: str) -> str:
        """Keep suffixes used for type detection without forwarding a chosen name or path."""
        basename = value.replace("\\", "/").rsplit("/", maxsplit=1)[-1]
        suffixes = "".join(Path(basename).suffixes)
        return f"submission{suffixes}" if suffixes else "submission"

    @field_validator("data_base64")
    @classmethod
    def require_valid_base64(cls, value: str) -> str:
        """Reject malformed or provider-oversized data before the quota ledger is touched."""
        try:
            decoded = base64.b64decode(value, validate=True)
        except (binascii.Error, ValueError) as error:
            raise ValueError("File data must be valid Base64") from error
        if len(decoded) >= MAX_INLINE_FILE_BYTES:
            raise ValueError("Each file must be smaller than 50 MB")
        return value

    @property
    def decoded_size(self) -> int:
        """Return the decoded length after validation without allocating the bytes again."""
        padding = len(self.data_base64) - len(self.data_base64.rstrip("="))
        return (len(self.data_base64) * 3 // 4) - padding


class CheckRubricFieldBody(BaseModel):
    """A staff-only Hive field the provider must fill as part of its evaluation."""

    id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=12000)
    type: Literal["text", "number", "multiple", "multiResponse"]
    lower_limit: int | None = None
    upper_limit: int | None = None
    choices: list[str] = Field(default_factory=list, max_length=500)

    @model_validator(mode="after")
    def require_ordered_limits(self) -> Self:
        """Reject an impossible scoring range before a quota entry is spent."""
        if (
            self.lower_limit is not None
            and self.upper_limit is not None
            and self.lower_limit > self.upper_limit
        ):
            raise ValueError("Rubric lower_limit cannot exceed upper_limit")
        return self


class CheckRequestBody(BaseModel):
    """What an AI autocheck container sends when it asks for a review.

    Deliberately small. The container is an unprivileged caller holding a shared token, so it
    tells us *what work* to look at and nothing about who it belongs to: the hanich and the
    curriculum position are resolved from the assignment id against Hive's own database.
    """

    assignment_id: int
    attempt_key: str
    response_id: int | None = None
    autocheck_run_id: int | None = None
    submission: str = ""
    traditional_autocheck: str = review.TRADITIONAL_ABSENT
    exercise_name: str = ""
    extra_context: dict[str, str] = {}
    files: list[CheckFileBody] = Field(default_factory=list, max_length=MAX_INLINE_FILES)
    rubric_fields: list[CheckRubricFieldBody] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def require_files_below_combined_limit(self) -> Self:
        """Apply the provider's combined inline-file ceiling before budget reservation."""
        if sum(file.decoded_size for file in self.files) >= MAX_INLINE_FILE_BYTES:
            raise ValueError("Combined file data must be smaller than 50 MB")
        rubric_ids = [field.id for field in self.rubric_fields]
        if len(rubric_ids) != len(set(rubric_ids)):
            raise ValueError("Rubric field ids must be unique")
        return self


def _autocheck_caller(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
) -> AutocheckRunClaims | None:
    """Authenticate an autocheck container, or refuse the request.

    Not the staff session gate: an autocheck container has no Hive cookie and cannot obtain one,
    exactly as an MCP client cannot. The token is shared by every image the course builds, so it
    authenticates the deployment rather than a person, and the endpoint is deliberately incapable
    of doing anything a person would need identity for.
    """
    services = _services_of(request)
    expected_legacy_token = autocheck_bearer_token(
        services.settings.hive_secret_key,
        services.store.autocheck_token_generation(),
    )
    presented = (authorization or "").removeprefix("Bearer ").strip()
    if presented and secrets.compare_digest(presented, expected_legacy_token):
        return None
    try:
        return verify_autocheck_run_token(presented, services.settings.hive_secret_key)
    except AutocheckRunTokenError as error:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "A valid autocheck token is required") from error


def _merge_request_snapshot(services: Services, repo: gitlab.RepoSpec, submission: str) -> gitlab.MergeRequestSnapshot:
    """Read the hanich's merge request, or raise ``GitLabError`` with a refusal reason."""
    client = services.gitlab_client()
    if client is None:
        raise gitlab.GitLabError(gitlab.REASON_NOT_CONFIGURED, "This deployment has no GitLab URL or token")
    try:
        return client.snapshot(repo, submission)
    finally:
        client.close()


def _register_check_routes(app: FastAPI) -> None:
    @app.post("/ai/internal/check")
    def run_ai_check(
        request: Request,
        body: CheckRequestBody,
        run_claims: Annotated[AutocheckRunClaims | None, Depends(_autocheck_caller)],
    ) -> dict[str, object]:
        """Run one metered AI check for an autocheck container.

        This is the only route by which a model can be reached on behalf of a hanich, and it is
        the reason the framework needs no provider credential: the credential, the egress ceiling
        and the budget all stay on this side of the wire. A container that wanted to skip the
        meter would have to have a provider of its own, and it has none.
        """
        services = _services_of(request)
        store = services.store
        actor = "autocheck"

        if run_claims is not None and (
            body.assignment_id != run_claims.assignment_id
            or body.response_id != run_claims.response_id
            or body.autocheck_run_id != run_claims.run_id
        ):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "The autocheck token does not authorize this run")

        context = services.database.exercise_context(body.assignment_id) if services.database else None
        if context is None:
            services.audit.record(
                actor=actor,
                action="check.refused",
                subject=f"assignment {body.assignment_id}",
                detail="assignment not found",
            )
            return {"allowed": False, "reason": "unknown_assignment"}

        if body.autocheck_run_id is not None:
            run_trigger = (
                services.database.autocheck_run_trigger(
                    body.assignment_id,
                    body.response_id,
                    body.autocheck_run_id,
                )
                if body.response_id is not None and services.database is not None
                else None
            )
            if run_trigger not in {AUTOCHECK_RUN_TRIGGER_INITIAL, AUTOCHECK_RUN_TRIGGER_MANUAL}:
                services.audit.record(
                    actor=actor,
                    action="check.refused",
                    subject=f"assignment {body.assignment_id}",
                    detail="invalid_autocheck_rerun",
                )
                return {"allowed": False, "reason": "invalid_autocheck_rerun"}
            if run_trigger == AUTOCHECK_RUN_TRIGGER_MANUAL:
                services.ledger.refresh_on_autocheck_rerun(body.assignment_id, body.autocheck_run_id)

        provider = store.provider()
        submission = body.submission
        repo = gitlab.repo_spec_from(context.on_creation_data, context.hanich_username)
        if repo is not None and provider is not None and store.features()["ai_autocheck"]:
            # Before run_check, so a missing MR or an unreachable GitLab never spends budget.
            try:
                snapshot = _merge_request_snapshot(services, repo, body.submission)
            except gitlab.GitLabError as error:
                services.audit.record(
                    actor=actor,
                    action="check.refused",
                    subject=f"assignment {body.assignment_id}",
                    detail=f"{error.reason}: {error}",
                )
                return {"allowed": False, "reason": error.reason}
            submission = "\n\n".join(part for part in (body.submission.strip(), snapshot.text) if part)
        outcome = review.run_check(
            review.CheckRequest(
                assignment_id=body.assignment_id,
                hanich_id=context.hanich_id,
                attempt_key=body.attempt_key,
                submission=submission,
                checker_notes=context.segel_brief,
                review_spec=review.load_review_spec(services.settings.curriculum_path, context.on_creation_data),
                exercise_name=context.exercise_name or body.exercise_name,
                subject_name=context.subject_name,
                module_name=context.module_name,
                traditional_autocheck=body.traditional_autocheck,
                extra_context=body.extra_context,
                files=tuple(
                    GenerationFile(
                        filename=file.filename,
                        media_type=file.media_type,
                        data_base64=file.data_base64,
                    )
                    for file in body.files
                ),
                rubric_fields=tuple(
                    review.RubricField(
                        field_id=rubric.id,
                        name=rubric.name,
                        description=rubric.description,
                        field_type=rubric.type,
                        lower_limit=rubric.lower_limit,
                        upper_limit=rubric.upper_limit,
                        choices=tuple(rubric.choices),
                    )
                    for rubric in body.rubric_fields
                ),
            ),
            review.CourseConfiguration(
                quota=store.quota(),
                provider_config=provider,
                ceiling=services.egress_ceiling(),
                redaction=services.redaction_policy(),
                base_prompt=store.prompt("review"),
                persona=store.persona(context.program_id, context.program_name).markdown,
                feature_enabled=store.features()["ai_autocheck"],
                pass_signal=store.pass_signal(),
            ),
            ledger=services.ledger,
        )

        services.audit.record(
            actor=actor,
            action="check.generated" if outcome.allowed else "check.refused",
            subject=f"assignment {body.assignment_id}",
            detail=f"{outcome.reason}; posts {outcome.response_type}" if outcome.allowed else outcome.reason,
            egress_class=EgressClass.parse(outcome.egress_class) if outcome.egress_class else None,
        )
        return {
            "allowed": outcome.allowed,
            "reason": outcome.reason,
            "outcome": outcome.outcome,
            "content": outcome.content,
            "response_type": outcome.response_type,
            "remaining": outcome.remaining,
            "model": outcome.model,
            "egress_class": outcome.egress_class,
            "rubric_values": [
                {"field_id": value.field_id, "content": value.content}
                for value in outcome.rubric_values
            ],
            "autocheck_title": store.autocheck_title(context.program_id),
        }


def _register_help_reply_routes(app: FastAPI) -> None:
    """Register checker-only JSON endpoints for human-reviewed help drafts."""

    @app.get("/ai/api/capabilities")
    def capabilities(request: Request, user: CheckerUser) -> dict[str, object]:
        services = _services_of(request)
        features = services.store.features()
        enabled = features["help_suggestion"]
        provider = services.store.provider()
        available = enabled and provider is not None
        reason = (
            ""
            if available
            else "feature_disabled"
            if not enabled
            else "no_provider"
            if provider is None
            else ""
        )
        collective_enabled = features["collective_rubric_review"]
        collective_available = collective_enabled and provider is not None
        collective_reason = (
            ""
            if collective_available
            else "feature_disabled"
            if not collective_enabled
            else "no_provider"
        )
        return {
            "help_reply": {"enabled": enabled, "available": available, "reason": reason or None},
            "collective_autocheck": {
                "enabled": collective_enabled,
                "available": collective_available,
                "reason": collective_reason or None,
            },
        }

    @app.post("/ai/api/help-replies/draft")
    def draft_help_reply(  # noqa: PLR0911 - refusal reasons map to distinct safe HTTP responses
        request: Request,
        body: HelpReplyRequest,
        user: CheckerUser,
    ) -> JSONResponse:
        services = _services_of(request)
        if not services.store.features()["help_suggestion"]:
            return _help_refusal(
                services,
                user,
                body.help_id,
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "feature_disabled",
                "AI drafting is disabled for this course.",
            )
        provider = services.store.provider()
        if provider is None:
            return _help_refusal(
                services,
                user,
                body.help_id,
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "no_provider",
                "AI drafting is not configured for this course.",
            )
        client = HiveHelpClient(
            services.settings.core_base_url,
            _bearer_from_request(request),
            file_base_url=services.settings.file_base_url,
        )
        try:
            context = client.load(body.help_id, acting_user_id=user.id)
        except HelpContextError as error:
            status_code, message = _help_context_error_details(error.code)
            return _help_refusal(services, user, body.help_id, status_code, error.code, message)
        finally:
            client.close()

        configuration = help_draft.HelpDraftConfiguration(
            provider_config=provider,
            ceiling=services.egress_ceiling(),
            redaction=services.redaction_policy(),
            base_prompt=services.store.prompt("help_reply"),
            persona=services.store.persona(context.program_id, context.program_name).markdown,
        )
        prepared = help_draft.prepare(context, configuration)
        output_ref = f"help-reply:{context.help_id}:{prepared.context_hash[:32]}"
        reservation = services.help_drafts.reserve(
            help_id=context.help_id,
            assignment_id=context.assignment_id,
            context_hash=prepared.context_hash,
            output_ref=output_ref,
            actor=user.username,
        )
        if not reservation.should_generate:
            if reservation.draft.status == STATUS_READY:
                services.audit.record(
                    actor=user.username,
                    action="help_reply.cached",
                    subject=f"help:{context.help_id}",
                    detail="cached draft",
                )
                return JSONResponse(
                    {
                        "draft": reservation.draft.content,
                        "output_ref": reservation.draft.output_ref,
                        "cached": True,
                        "warnings": list(context.warnings),
                    }
                )
            if reservation.draft.status == STATUS_PENDING:
                return _help_refusal(
                    services,
                    user,
                    context.help_id,
                    status.HTTP_409_CONFLICT,
                    "generation_in_progress",
                    "A draft for this version of the thread is already being prepared.",
                )
            return _help_refusal(
                services,
                user,
                context.help_id,
                status.HTTP_409_CONFLICT,
                reservation.draft.failure_reason or "generation_interrupted",
                "The previous draft attempt did not complete. Please write the reply manually "
                "or change the thread context.",
            )

        try:
            generated = help_draft.generate(context, configuration, prepared)
        except help_draft.HelpDraftError as error:
            services.help_drafts.fail(output_ref, error.code, egress_class=provider.egress_class.wire_name)
            services.audit.record(
                actor=user.username,
                action="help_reply.failed",
                subject=f"help:{context.help_id}",
                detail=error.code,
                egress_class=provider.egress_class,
            )
            return _api_error(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                error.code,
                "The AI provider could not prepare a draft. Your reply was not changed.",
            )

        services.help_drafts.complete(
            output_ref,
            content=generated.content,
            model=generated.model,
            egress_class=generated.egress_class,
        )
        services.audit.record(
            actor=user.username,
            action="help_reply.generated",
            subject=f"help:{context.help_id}",
            detail=f"model {generated.model}",
            egress_class=provider.egress_class,
        )
        return JSONResponse(
            {
                "draft": generated.content,
                "output_ref": output_ref,
                "cached": False,
                "warnings": list(context.warnings),
            }
        )


def _collective_error(error: collective.CollectiveReviewError) -> JSONResponse:
    """Map a safe collective-review failure to Hive's frontend error envelope."""
    statuses = {
        "exercise_not_found": status.HTTP_404_NOT_FOUND,
        "preview_not_found": status.HTTP_404_NOT_FOUND,
        "preview_stale": status.HTTP_409_CONFLICT,
        "invalid_weight": status.HTTP_422_UNPROCESSABLE_ENTITY,
        "invalid_provider_output": status.HTTP_502_BAD_GATEWAY,
        "post_failed": status.HTTP_502_BAD_GATEWAY,
    }
    return _api_error(statuses.get(error.code, status.HTTP_503_SERVICE_UNAVAILABLE), error.code, error.message)


def _collective_payload(
    preview: StoredCollectivePreview,
    *,
    warnings: tuple[str, ...],
    cached: bool,
    reused_generation: bool,
) -> dict[str, object]:
    """Render a stored preview in the contract consumed by Hive's frontend."""
    return {
        "preview_id": preview.preview_id,
        "exercise_id": preview.exercise_id,
        "relative_weight": preview.relative_weight,
        "rubrics": preview.rubrics,
        "results": preview.results,
        "warnings": list(warnings),
        "model": preview.model,
        "egress_class": preview.egress_class,
        "input_tokens": preview.input_tokens,
        "output_tokens": preview.output_tokens,
        "reused_generation": reused_generation,
        "cached": cached,
        "applied": preview.applied,
    }


def _register_collective_review_routes(app: FastAPI) -> None:  # noqa: PLR0915
    """Register Segel-only preview and explicitly confirmed apply endpoints."""

    @app.post("/ai/api/collective-reviews/preview")
    def preview_collective_review(
        request: Request,
        body: CollectivePreviewRequest,
        user: SegelApiUser,
    ) -> JSONResponse:
        services = _services_of(request)
        if not services.store.features()["collective_rubric_review"]:
            return _api_error(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "feature_disabled",
                "Collective AI rubric preview is disabled in AI settings.",
            )
        provider = services.store.provider()
        if provider is None:
            return _api_error(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "no_provider",
                "Configure an AI provider before generating a rubric preview.",
            )
        client = collective.HiveCollectiveClient(
            services.settings.core_base_url,
            _bearer_from_request(request),
            file_base_url=services.settings.file_base_url,
        )
        try:
            context = client.load(body.exercise_id)
        except collective.CollectiveReviewError as error:
            services.audit.record(
                actor=user.username,
                action="collective_review.refused",
                subject=f"exercise:{body.exercise_id}",
                detail=error.code,
            )
            return _collective_error(error)
        finally:
            client.close()

        previous = services.collective_reviews.latest_for_source(context.source_hash)
        if previous is not None and previous.relative_weight == body.relative_weight and not previous.applied:
            services.audit.record(
                actor=user.username,
                action="collective_review.cached",
                subject=f"exercise:{body.exercise_id}",
                detail=previous.preview_id,
            )
            return JSONResponse(
                _collective_payload(previous, warnings=context.warnings, cached=True, reused_generation=False)
            )

        reused = previous is not None
        if previous is None:
            try:
                generated = collective.generate(
                    context,
                    provider_config=provider,
                    ceiling=services.egress_ceiling(),
                    redaction=services.redaction_policy(),
                    persona=services.store.persona(context.program_id, context.program_name).markdown,
                )
            except collective.CollectiveReviewError as error:
                services.audit.record(
                    actor=user.username,
                    action="collective_review.failed",
                    subject=f"exercise:{body.exercise_id}",
                    detail=error.code,
                    egress_class=provider.egress_class,
                )
                return _collective_error(error)
            generation = generated.generation
            model = generated.model
            egress_class = generated.egress_class
            input_tokens = generated.input_tokens
            output_tokens = generated.output_tokens
        else:
            generation = previous.generation
            model = previous.model
            egress_class = previous.egress_class
            input_tokens = previous.input_tokens
            output_tokens = previous.output_tokens

        results = collective.blend_generation(generation, body.relative_weight)
        stored = services.collective_reviews.save(
            preview_id=collective.new_preview_id(),
            exercise_id=body.exercise_id,
            source_hash=context.source_hash,
            relative_weight=body.relative_weight,
            rubrics=[rubric.public_dict() for rubric in context.rubrics],
            generation=generation,
            results=results,
            model=model,
            egress_class=egress_class,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            actor=user.username,
        )
        services.audit.record(
            actor=user.username,
            action="collective_review.reweighted" if reused else "collective_review.generated",
            subject=f"exercise:{body.exercise_id}",
            detail=f"{len(results)} submissions; cohort weight {body.relative_weight}%",
            egress_class=provider.egress_class if not reused else None,
        )
        return JSONResponse(
            _collective_payload(stored, warnings=context.warnings, cached=False, reused_generation=reused)
        )

    @app.post("/ai/api/collective-reviews/apply")
    def apply_collective_review(
        request: Request,
        body: CollectiveApplyRequest,
        user: SegelApiUser,
    ) -> JSONResponse:
        services = _services_of(request)
        if not services.store.features()["collective_rubric_review"]:
            return _api_error(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "feature_disabled",
                "Collective AI rubric preview is disabled in AI settings.",
            )
        preview = services.collective_reviews.get(body.preview_id)
        if preview is None:
            return _collective_error(
                collective.CollectiveReviewError("preview_not_found", "That rubric preview is unavailable.")
            )
        if preview.applied:
            return JSONResponse(
                {
                    "preview_id": preview.preview_id,
                    "applied": True,
                    "applied_count": len(preview.results),
                    "cached": True,
                }
            )

        client = collective.HiveCollectiveClient(
            services.settings.core_base_url,
            _bearer_from_request(request),
            file_base_url=services.settings.file_base_url,
        )
        try:
            current = client.load(preview.exercise_id)
            if current.source_hash != preview.source_hash:
                raise collective.CollectiveReviewError(
                    "preview_stale",
                    "A submission or rubric changed after this preview. Generate a new preview before posting.",
                )
            posted = services.collective_reviews.posted_assignments(preview.preview_id)
            for result in preview.results:
                assignment_id = int(result["assignment_id"])
                if assignment_id in posted:
                    continue
                rubrics = result.get("rubrics")
                if not isinstance(rubrics, list):
                    raise collective.CollectiveReviewError("preview_not_found", "That rubric preview is invalid.")
                response_id = client.post(assignment_id, rubrics)
                services.collective_reviews.record_post(preview.preview_id, assignment_id, response_id)
        except collective.CollectiveReviewError as error:
            services.audit.record(
                actor=user.username,
                action="collective_review.apply_failed",
                subject=f"exercise:{preview.exercise_id}",
                detail=error.code,
            )
            return _collective_error(error)
        finally:
            client.close()

        services.collective_reviews.mark_applied(preview.preview_id)
        services.audit.record(
            actor=user.username,
            action="collective_review.applied",
            subject=f"exercise:{preview.exercise_id}",
            detail=f"{len(preview.results)} staff-only rubric responses",
        )
        return JSONResponse(
            {
                "preview_id": preview.preview_id,
                "applied": True,
                "applied_count": len(preview.results),
                "cached": False,
            }
        )


def _bearer_from_request(request: Request) -> str:
    """Read the already-required bearer token without accepting a cookie fallback."""
    token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    if not token:
        msg = "A Hive bearer token is required"
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, msg)
    return token


def _help_context_error(code: str) -> JSONResponse:
    """Map context loading failures to non-sensitive checker messages."""
    status_code, message = _help_context_error_details(code)
    return _api_error(status_code, code, message)


def _help_context_error_details(code: str) -> tuple[int, str]:
    """Return the HTTP status and safe display text for one context failure."""
    errors = {
        "help_not_found": (status.HTTP_404_NOT_FOUND, "That help thread is unavailable."),
        "unsupported_help_type": (
            status.HTTP_400_BAD_REQUEST,
            "AI drafting is available only for exercise help threads.",
        ),
        "not_lock_owner": (status.HTTP_403_FORBIDDEN, "Lock this help thread before requesting a draft."),
        "no_assignment": (status.HTTP_400_BAD_REQUEST, "The matching assignment is unavailable."),
    }
    return errors.get(
        code,
        (status.HTTP_503_SERVICE_UNAVAILABLE, "Hive context is unavailable."),
    )


def create_app(services: Services) -> FastAPI:
    """Build the FastAPI application around a set of services."""
    app = FastAPI(title="Hive AI", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.services = services
    # The stylesheet and Hive's body font. Mounted under /ai/ so nginx's existing
    # auth_request covers it too, rather than opening a second unguarded path.
    app.mount("/ai/static", StaticFiles(directory=str(STATIC_DIRECTORY)), name="static")
    _register_overview_routes(app)
    _register_prompt_routes(app)
    _register_settings_routes(app)
    _register_autocheck_title_route(app)
    _register_provider_routes(app)
    _register_audit_routes(app)
    _register_mcp_routes(app)
    _register_check_routes(app)
    _register_help_reply_routes(app)
    _register_collective_review_routes(app)
    return app
