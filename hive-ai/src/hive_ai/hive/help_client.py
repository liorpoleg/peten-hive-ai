"""Permission-filtered Hive reads used to draft an exercise help reply."""

from __future__ import annotations

import base64
import mimetypes
from dataclasses import dataclass
from typing import Any

import httpx

from hive_ai.providers.base import GenerationFile

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
MAX_ATTACHMENTS = 4
MAX_CHECKERS_BRIEF_CHARACTERS = 8_000
MAX_INSTRUCTION_CHARACTERS = 24_000
MAX_RESPONSE_CHARACTERS = 8_000
MAX_SUFFIX_CHARACTERS = 10
MAX_TOTAL_FILE_BYTES = 30 * 1024 * 1024

_ALLOWED_FILE_TYPES = frozenset(
    {
        "application/json",
        "application/pdf",
        "application/x-pdf",
        "image/gif",
        "image/jpeg",
        "image/png",
        "image/webp",
        "text/csv",
        "text/markdown",
        "text/plain",
        "text/x-python",
    }
)


class HelpContextError(RuntimeError):
    """A safe, stable reason that the draft route can expose to a checker."""

    def __init__(self, code: str) -> None:
        """Keep a stable machine-readable refusal code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class HelpMessage:
    """One already-visible help response, without a personal identity."""

    role: str
    contents: str
    file_name: str
    id: int


@dataclass(frozen=True, slots=True)
class HelpContext:
    """The trusted context used by the provider-neutral draft use case."""

    help_id: int
    assignment_id: int
    hanich_id: int
    program_id: int
    program_name: str
    subject_name: str
    module_name: str
    exercise_name: str
    title: str
    checkers_brief: str
    messages: tuple[HelpMessage, ...]
    instruction: str
    files: tuple[GenerationFile, ...]
    warnings: tuple[str, ...]


def _object(value: object, code: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise HelpContextError(code)
    return value


def _integer(value: object, code: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise HelpContextError(code)
    try:
        return int(value)
    except (TypeError, ValueError) as error:
        raise HelpContextError(code) from error


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _collection(value: object, code: str) -> list[dict[str, Any]]:
    values = value.get("results") if isinstance(value, dict) and "results" in value else value
    if not isinstance(values, list):
        raise HelpContextError(code)
    return [_object(item, code) for item in values]


def _media_type(filename: str, header: str) -> str:
    candidate = header.split(";", maxsplit=1)[0].strip().lower()
    if candidate in _ALLOWED_FILE_TYPES:
        return candidate
    guessed, _ = mimetypes.guess_type(filename)
    return guessed if guessed in _ALLOWED_FILE_TYPES else ""


class HiveHelpClient:
    """A tiny bearer-authenticated Hive reader, intentionally separate from identity lookup."""

    def __init__(
        self,
        core_base_url: str,
        token: str,
        *,
        file_base_url: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """Open a short-lived core client for one authenticated checker request."""
        self._file_base_url = (file_base_url or core_base_url).rstrip("/")
        self._client = httpx.Client(
            base_url=core_base_url.rstrip("/"),
            timeout=10.0,
            transport=transport,
            headers={"Authorization": f"Bearer {token}"},
        )

    def close(self) -> None:
        """Close the short-lived request client."""
        self._client.close()

    def _get_json(self, path: str, *, params: dict[str, str] | None = None, code: str = "core_unavailable") -> object:
        try:
            response = self._client.get(path, params=params)
        except httpx.HTTPError as error:
            raise HelpContextError("core_unavailable") from error
        if response.status_code == httpx.codes.NOT_FOUND:
            raise HelpContextError("help_not_found" if path.startswith("/help/") else code)
        if response.status_code != httpx.codes.OK:
            raise HelpContextError(code)
        try:
            return response.json()
        except ValueError as error:
            raise HelpContextError(code) from error

    def _download_file(self, path: str, filename: str) -> tuple[GenerationFile | None, str | None]:
        try:
            # Core authorizes downloads but delegates their bytes to nginx with
            # X-Accel-Redirect. Calling Core directly therefore returns a successful,
            # empty response. Use nginx's public Core route for files so the internal
            # redirect is resolved while retaining the same bearer authorization.
            with self._client.stream("GET", f"{self._file_base_url}{path}") as response:
                if response.status_code != httpx.codes.OK:
                    return None, "An attachment could not be read."
                data = bytearray()
                for part in response.iter_bytes():
                    data.extend(part)
                    if len(data) >= MAX_ATTACHMENT_BYTES:
                        return None, "An attachment was too large to include."
                media_type = _media_type(filename, response.headers.get("content-type", ""))
        except httpx.HTTPError:
            return None, "An attachment could not be read."
        if not data:
            return None, "An attachment was empty and could not be included."
        if not media_type:
            return None, "An attachment type is not supported by the configured draft feature."
        return (
            GenerationFile(
                filename=filename,
                media_type=media_type,
                data_base64=base64.b64encode(data).decode("ascii"),
            ),
            None,
        )

    def load(self, help_id: int, *, acting_user_id: int) -> HelpContext:  # noqa: PLR0912, PLR0915
        """Load only the context the acting checker already has permission to see."""
        help_object = _object(self._get_json(f"/help/{help_id}/"), "help_not_found")
        if _text(help_object.get("help_type")) != "Exercise":
            raise HelpContextError("unsupported_help_type")
        if _integer(help_object.get("checker"), "not_lock_owner") != acting_user_id:
            raise HelpContextError("not_lock_owner")
        exercise = _object(help_object.get("for_exercise"), "unsupported_help_type")
        exercise_id = _integer(exercise.get("id"), "unsupported_help_type")
        hanich_id = _integer(help_object.get("user"), "help_not_found")

        assignments = _collection(
            self._get_json(
                "/assignments/",
                params={"user__id__in": str(hanich_id), "exercise__id": str(exercise_id)},
                code="no_assignment",
            ),
            "no_assignment",
        )
        if len(assignments) != 1:
            raise HelpContextError("no_assignment")
        assignment_id = _integer(assignments[0].get("id"), "no_assignment")

        hanich = _object(self._get_json(f"/management/users/{hanich_id}/"), "core_unavailable")
        subject_id = _integer(exercise.get("parent_subject"), "core_unavailable")
        subject = _object(self._get_json(f"/course/subjects/{subject_id}/"), "core_unavailable")
        program_id = _integer(subject.get("parent_program"), "core_unavailable")
        program = _object(self._get_json(f"/course/programs/{program_id}/"), "core_unavailable")

        responses = help_object.get("responses")
        if not isinstance(responses, list):
            raise HelpContextError("core_unavailable")
        messages: list[HelpMessage] = []
        attachments: list[tuple[int, str]] = []
        for response in responses:
            item = _object(response, "core_unavailable")
            author_id = _integer(item.get("user"), "core_unavailable")
            contents = _text(item.get("contents"))[:MAX_RESPONSE_CHARACTERS]
            filename = _text(item.get("file_name"))
            response_id = _integer(item.get("id"), "core_unavailable")
            messages.append(
                HelpMessage(
                    role="Hanich" if author_id == hanich_id else "Staff",
                    contents=contents,
                    file_name=filename,
                    id=response_id,
                )
            )
            if filename:
                attachments.append((response_id, filename))

        instruction = ""
        preview = _text(exercise.get("preview"))
        if preview == "Markdown":
            try:
                response = self._client.get(f"/course/exercises/{exercise_id}/preview/")
                if response.status_code == httpx.codes.OK:
                    instruction = response.text[:MAX_INSTRUCTION_CHARACTERS]
            except httpx.HTTPError:
                pass

        files: list[GenerationFile] = []
        warnings: list[str] = []
        if preview == "PDF":
            file, warning = self._download_file(
                f"/course/exercises/{exercise_id}/preview/",
                "exercise-instructions.pdf",
            )
            if file is not None:
                files.append(file)
            if warning is not None:
                warnings.append("The exercise instructions PDF could not be included.")
        for position, (response_id, filename) in enumerate(reversed(attachments[-MAX_ATTACHMENTS:]), start=1):
            path = f"/help/{help_id}/responses/{response_id}/student_files/"
            suffix = filename.replace("\\", "/").rsplit("/", maxsplit=1)[-1].rsplit(".", maxsplit=1)[-1]
            safe_suffix = suffix if suffix.isalnum() and len(suffix) <= MAX_SUFFIX_CHARACTERS else ""
            safe_name = f"thread-attachment-{position}" + (f".{safe_suffix}" if safe_suffix else "")
            file, warning = self._download_file(path, safe_name)
            if file is not None:
                files.append(file)
            if warning is not None:
                warnings.append(warning)

        total_file_bytes = sum(len(base64.b64decode(file.data_base64)) for file in files)
        while total_file_bytes >= MAX_TOTAL_FILE_BYTES:
            removed = files.pop()
            total_file_bytes -= len(base64.b64decode(removed.data_base64))
            warnings.append("Some attachments could not be included because their total size was too large.")

        return HelpContext(
            help_id=help_id,
            assignment_id=assignment_id,
            hanich_id=hanich_id,
            program_id=program_id,
            program_name=_text(program.get("name")),
            subject_name=_text(exercise.get("parent_subject_name")),
            module_name=_text(exercise.get("parent_module_name")),
            exercise_name=_text(exercise.get("name")),
            title=_text(help_object.get("title")),
            checkers_brief=_text(hanich.get("checkers_brief"))[:MAX_CHECKERS_BRIEF_CHARACTERS],
            messages=tuple(messages),
            instruction=instruction,
            files=tuple(files),
            warnings=tuple(dict.fromkeys(warnings)),
        )
