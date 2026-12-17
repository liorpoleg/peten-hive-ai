"""Read a hanich's GitLab merge request so an AI check can review the whole solution.

An exercise whose ``on_creation_data`` carries a ``gitlab`` section had a personal repository
created for each hanich by the Assignment Service. When the hanich submits in Hive, the AI check
reviews what their merge request contains rather than only the text typed into Hive.

Two decisions shape this module:

- **The whole piece of work, not the latest push.** The MR's source head is compared with its
  target branch, and every added or modified file is fetched at full content. A Redo that adds
  one small commit is therefore still reviewed against everything the hanich has written.
- **Identity stays here.** The repository path contains the hanich's username, so neither the
  path nor the MR's web URL is ever put into the text this module returns. The model sees file
  paths inside the repository, branch names, and the MR's number and title.

The token is read-only (``read_api``) and lives only in this sidecar. It never reaches the
autocheck container, where student code may run, nor the hanich's repository.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import quote, urlsplit

import httpx

logger = logging.getLogger(__name__)

#: Refusal reasons, reported to the autocheck plugin and the audit log as stable wire values.
REASON_NOT_CONFIGURED = "gitlab_not_configured"
REASON_NO_PROJECT = "gitlab_project_not_found"
REASON_NO_MERGE_REQUEST = "gitlab_no_merge_request"
REASON_UNAVAILABLE = "gitlab_unavailable"

#: How much repository text one review may carry. The review module truncates a submission at
#: 24,000 characters; staying below that leaves room for whatever the hanich typed into Hive.
DEFAULT_CHARACTER_BUDGET = 20000

#: Files larger than this are listed as skipped rather than fetched.
MAX_FILE_BYTES = 200_000

_BINARY_SUFFIXES = frozenset(
    {
        ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp", ".svg", ".pdf", ".zip", ".gz",
        ".tar", ".7z", ".rar", ".jar", ".war", ".class", ".exe", ".dll", ".so", ".dylib", ".o",
        ".a", ".pyc", ".whl", ".bin", ".dat", ".db", ".sqlite", ".sqlite3", ".mp3", ".mp4",
        ".wav", ".avi", ".mov", ".ttf", ".otf", ".woff", ".woff2", ".eot", ".lock",
    }
)  # fmt: skip

_LANGUAGES = {
    ".py": "python", ".js": "javascript", ".ts": "typescript", ".tsx": "tsx", ".jsx": "jsx",
    ".java": "java", ".cs": "csharp", ".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp",
    ".go": "go", ".rs": "rust", ".rb": "ruby", ".php": "php", ".kt": "kotlin", ".swift": "swift",
    ".sh": "bash", ".ps1": "powershell", ".sql": "sql", ".html": "html", ".css": "css",
    ".json": "json", ".yaml": "yaml", ".yml": "yaml", ".toml": "toml", ".md": "markdown",
    ".xml": "xml", ".dockerfile": "dockerfile",
}  # fmt: skip

_MERGE_REQUEST_URL = re.compile(r"https?://[^\s<>()\"']+?/-/merge_requests/(\d+)")


class GitLabError(RuntimeError):
    """Raised when the merge request cannot be read; ``reason`` is the refusal wire value."""

    def __init__(self, reason: str, message: str) -> None:
        """Keep the stable reason separate from the human-readable detail."""
        super().__init__(message)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class GitLabSettings:
    """Where GitLab is and how to authenticate to it."""

    url: str
    token: str
    verify: bool | str = True
    timeout_seconds: float = 30.0


@dataclass(frozen=True, slots=True)
class RepoSpec:
    """One hanich's repository for one exercise, as the Assignment Service created it."""

    namespace: str
    username: str
    repo_name: str
    base_branch: str = ""
    work_branch: str = ""

    @property
    def project_path(self) -> str:
        """Return ``<namespace>/<username>/<repo>``, the Assignment Service's own rule.

        Mirrors ``GetProject`` in the Assignment Service, which replaces spaces in the repository
        name with underscores when it forks the template.
        """
        repo = self.repo_name.replace(" ", "_")
        return "/".join(part.strip("/") for part in (self.namespace, self.username, repo))


@dataclass(frozen=True, slots=True)
class MergeRequestSnapshot:
    """The text a review receives, plus what was left out and why."""

    iid: int
    text: str
    included: tuple[str, ...] = ()
    skipped: tuple[tuple[str, str], ...] = field(default_factory=tuple)


def repo_spec_from(on_creation_data: Mapping[str, Any], username: str) -> RepoSpec | None:
    """Return the repository an exercise's ``on_creation_data`` describes, or None.

    Both the current and the legacy Assignment Service formats are accepted, exactly as the
    service itself accepts them (``convertFormats``).
    """
    section = on_creation_data.get("gitlab") if isinstance(on_creation_data, Mapping) else None
    if not isinstance(section, Mapping) or not username:
        return None
    namespace = str(section.get("namespace") or section.get("dst_namespace") or "")
    repo_name = str(section.get("new_repo_name") or section.get("project_name") or "")
    if not namespace or not repo_name:
        return None
    return RepoSpec(
        namespace=namespace,
        username=username,
        repo_name=repo_name,
        base_branch=str(section.get("base_branch_name") or ""),
        work_branch=str(section.get("work_branch_name") or ""),
    )


def merge_request_iid_from(text: str, project_path: str) -> int | None:
    """Return the MR number of the first link in ``text`` that points into this project.

    A link into any other project is ignored, so a hanich cannot have someone else's work
    reviewed by pasting its URL.
    """
    for match in _MERGE_REQUEST_URL.finditer(text):
        path = urlsplit(match.group(0)).path.split("/-/merge_requests/")[0].strip("/")
        if path.lower() == project_path.lower():
            return int(match.group(1))
    return None


def _language(path: str) -> str:
    pure = PurePosixPath(path)
    if pure.name.lower() == "dockerfile":
        return "dockerfile"
    return _LANGUAGES.get(pure.suffix.lower(), "")


def _fence(content: str) -> str:
    fence = "```"
    while fence in content:
        fence += "`"
    return fence


class GitLabClient:
    """A small read-only GitLab API client: one project, one merge request, its files."""

    def __init__(self, settings: GitLabSettings, *, transport: httpx.BaseTransport | None = None) -> None:
        """Build the HTTP client; no request is made until :meth:`snapshot` is called."""
        self._client = httpx.Client(
            base_url=settings.url.rstrip("/") + "/api/v4",
            headers={"PRIVATE-TOKEN": settings.token},
            timeout=settings.timeout_seconds,
            verify=settings.verify,
            transport=transport,
        )

    def close(self) -> None:
        """Release the underlying connection pool."""
        self._client.close()

    def _get(self, path: str, *, params: Mapping[str, str] | None = None) -> httpx.Response:
        try:
            response = self._client.get(path, params=params)
        except httpx.HTTPError as error:
            logger.warning("GitLab request failed: %s", error)
            raise GitLabError(REASON_UNAVAILABLE, "GitLab could not be reached") from error
        if response.status_code in {401, 403}:
            logger.warning("GitLab refused the credential (%s) for %s", response.status_code, path)
            raise GitLabError(REASON_UNAVAILABLE, "GitLab refused the configured token")
        return response

    def _json(self, path: str, *, params: Mapping[str, str] | None = None) -> Any:
        response = self._get(path, params=params)
        if response.status_code >= 400:  # noqa: PLR2004 - HTTP error class boundary
            raise GitLabError(REASON_UNAVAILABLE, f"GitLab answered {response.status_code} for {path}")
        try:
            return response.json()
        except ValueError as error:
            raise GitLabError(REASON_UNAVAILABLE, f"GitLab answered {path} with something that is not JSON") from error

    def _project_id(self, repo: RepoSpec) -> int:
        response = self._get(f"/projects/{quote(repo.project_path, safe='')}")
        if response.status_code == 404:  # noqa: PLR2004 - HTTP Not Found
            raise GitLabError(REASON_NO_PROJECT, "The hanich's repository does not exist in GitLab")
        if response.status_code >= 400:  # noqa: PLR2004 - HTTP error class boundary
            raise GitLabError(REASON_UNAVAILABLE, f"GitLab answered {response.status_code} for the project")
        return int(response.json()["id"])

    def _merge_request(self, project_id: int, repo: RepoSpec, submission: str) -> dict[str, Any]:
        iid = merge_request_iid_from(submission, repo.project_path)
        if iid is None:
            params = {"state": "opened", "order_by": "updated_at", "sort": "desc", "per_page": "1"}
            if repo.work_branch:
                params["source_branch"] = repo.work_branch
            if repo.base_branch:
                params["target_branch"] = repo.base_branch
            found = self._json(f"/projects/{project_id}/merge_requests", params=params)
            if not isinstance(found, list) or not found:
                raise GitLabError(REASON_NO_MERGE_REQUEST, "The hanich has no open merge request")
            iid = int(found[0]["iid"])
        response = self._get(f"/projects/{project_id}/merge_requests/{iid}")
        if response.status_code == 404:  # noqa: PLR2004 - HTTP Not Found
            raise GitLabError(REASON_NO_MERGE_REQUEST, f"Merge request !{iid} does not exist")
        if response.status_code >= 400:  # noqa: PLR2004 - HTTP error class boundary
            raise GitLabError(REASON_UNAVAILABLE, f"GitLab answered {response.status_code} for !{iid}")
        merge_request: dict[str, Any] = response.json()
        return merge_request

    def _raw_file(self, project_id: int, path: str, ref: str) -> bytes | None:
        response = self._get(
            f"/projects/{project_id}/repository/files/{quote(path, safe='')}/raw",
            params={"ref": ref},
        )
        if response.status_code >= 400:  # noqa: PLR2004 - HTTP error class boundary
            return None
        return response.content

    def snapshot(
        self,
        repo: RepoSpec,
        submission: str = "",
        *,
        character_budget: int = DEFAULT_CHARACTER_BUDGET,
    ) -> MergeRequestSnapshot:
        """Return the full content of every file the MR adds or changes, against its target.

        ``submission`` is what the hanich typed into Hive; an MR link in it selects that MR, as
        long as the link points into the hanich's own repository.
        """
        project_id = self._project_id(repo)
        merge_request = self._merge_request(project_id, repo, submission)
        iid = int(merge_request["iid"])
        head = str(merge_request.get("sha") or "")
        source = str(merge_request.get("source_branch") or "")
        target = str(merge_request.get("target_branch") or repo.base_branch or "main")
        if not head:
            raise GitLabError(REASON_NO_MERGE_REQUEST, f"Merge request !{iid} has no commits")

        comparison = self._json(
            f"/projects/{project_id}/repository/compare",
            params={"from": target, "to": head, "straight": "false"},
        )
        diffs = comparison.get("diffs", []) if isinstance(comparison, dict) else []
        changes = [diff for diff in diffs if isinstance(diff, dict) and not diff.get("deleted_file")]
        # Files the hanich created come first: in an exercise repository they are the solution.
        changes.sort(key=lambda diff: (not diff.get("new_file"), str(diff.get("new_path", ""))))

        sections: list[str] = []
        included: list[str] = []
        skipped: list[tuple[str, str]] = []
        remaining = character_budget
        for diff in changes:
            path = str(diff.get("new_path") or "")
            if not path:
                continue
            kind = "new" if diff.get("new_file") else "modified"
            if PurePosixPath(path).suffix.lower() in _BINARY_SUFFIXES:
                skipped.append((path, "binary"))
                continue
            raw = self._raw_file(project_id, path, head)
            if raw is None:
                skipped.append((path, "unreadable"))
                continue
            if len(raw) > MAX_FILE_BYTES:
                skipped.append((path, "too large"))
                continue
            if b"\x00" in raw:
                skipped.append((path, "binary"))
                continue
            content = raw.decode("utf-8", errors="replace")
            fence = _fence(content)
            section = f"### {path} ({kind})\n{fence}{_language(path)}\n{content.rstrip()}\n{fence}"
            if len(section) > remaining:
                skipped.append((path, "over the review size limit"))
                continue
            sections.append(section)
            included.append(path)
            remaining -= len(section)

        header = (
            f"Merge request !{iid}: {merge_request.get('title', '')}\n"
            f"Full contents of every file added or changed on branch '{source}' "
            f"compared with '{target}' (commit {head[:12]})."
        )
        parts = [header, *sections]
        if not changes:
            parts.append("The merge request adds or changes no files compared with the target branch.")
        if skipped:
            parts.append("Files not included:\n" + "\n".join(f"- {path} ({why})" for path, why in skipped))
        return MergeRequestSnapshot(
            iid=iid,
            text="\n\n".join(parts),
            included=tuple(included),
            skipped=tuple(skipped),
        )
