"""Reading a hanich's merge request: which MR, which files, and what never leaves."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import unquote

import httpx
import pytest

from hive_ai import gitlab

PROJECT_PATH = "course/hanichim/hanich12/aaaa"
PROJECT_ID = 99
HEAD = "c0ffee1234567890"


@dataclass
class FakeGitLab:
    """A minimal GitLab: one project, its merge requests, a comparison and raw files."""

    merge_requests: list[dict[str, object]] = field(
        default_factory=lambda: [
            {"iid": 3, "title": "Solution", "sha": HEAD, "source_branch": "dev", "target_branch": "main"},
        ]
    )
    diffs: list[dict[str, object]] = field(default_factory=list)
    files: dict[str, bytes] = field(default_factory=dict)
    status: int = 200
    seen: list[httpx.Request] = field(default_factory=list)

    def handler(self, request: httpx.Request) -> httpx.Response:  # noqa: PLR0911 - one branch per route
        self.seen.append(request)
        path = unquote(request.url.raw_path.decode().split("?")[0]).removeprefix("/api/v4")
        if self.status != 200:  # noqa: PLR2004
            return httpx.Response(self.status)
        if path == f"/projects/{PROJECT_PATH}":
            return httpx.Response(200, json={"id": PROJECT_ID})
        if path.startswith("/projects/") and path.count("/") == 2:  # noqa: PLR2004 - unknown project
            return httpx.Response(404)
        if path == f"/projects/{PROJECT_ID}/merge_requests":
            opened = [mr for mr in self.merge_requests if mr.get("state", "opened") == "opened"]
            return httpx.Response(200, json=opened)
        if path.startswith(f"/projects/{PROJECT_ID}/merge_requests/"):
            iid = int(path.rsplit("/", 1)[1])
            match = [mr for mr in self.merge_requests if mr["iid"] == iid]
            return httpx.Response(200, json=match[0]) if match else httpx.Response(404)
        if path == f"/projects/{PROJECT_ID}/repository/compare":
            return httpx.Response(200, json={"diffs": self.diffs})
        prefix = f"/projects/{PROJECT_ID}/repository/files/"
        if path.startswith(prefix) and path.endswith("/raw"):
            name = path.removeprefix(prefix).removesuffix("/raw")
            return httpx.Response(200, content=self.files[name]) if name in self.files else httpx.Response(404)
        return httpx.Response(404)


def _client(fake: FakeGitLab) -> gitlab.GitLabClient:
    handler: Callable[[httpx.Request], httpx.Response] = fake.handler
    return gitlab.GitLabClient(
        gitlab.GitLabSettings(url="https://gitlab.example", token="t"),
        transport=httpx.MockTransport(handler),
    )


REPO = gitlab.RepoSpec(
    namespace="course/hanichim",
    username="hanich12",
    repo_name="aaaa",
    base_branch="main",
    work_branch="dev",
)


def test_project_path_follows_the_assignment_service_rule() -> None:
    spec = gitlab.RepoSpec(namespace="course/hanichim/", username="hanich12", repo_name="The Cloner")
    assert spec.project_path == "course/hanichim/hanich12/The_Cloner"


def test_repo_spec_reads_current_and_legacy_formats() -> None:
    current = {"gitlab": {"namespace": "a/b", "new_repo_name": "x", "work_branch_name": "dev"}}
    legacy = {"gitlab": {"dst_namespace": "a/b", "project_name": "x"}}
    assert gitlab.repo_spec_from(current, "h1") == gitlab.RepoSpec("a/b", "h1", "x", "", "dev")
    assert gitlab.repo_spec_from(legacy, "h1") == gitlab.RepoSpec("a/b", "h1", "x")
    assert gitlab.repo_spec_from({}, "h1") is None
    assert gitlab.repo_spec_from(current, "") is None


def test_a_link_into_another_project_is_ignored() -> None:
    own = f"see https://gitlab.example/{PROJECT_PATH}/-/merge_requests/7 please"
    other = "https://gitlab.example/course/hanichim/hanich13/aaaa/-/merge_requests/7"
    assert gitlab.merge_request_iid_from(own, PROJECT_PATH) == 7
    assert gitlab.merge_request_iid_from(other, PROJECT_PATH) is None


def test_whole_solution_is_reviewed_with_new_files_first() -> None:
    fake = FakeGitLab(
        diffs=[
            {"new_path": "README.md", "new_file": False},
            {"new_path": "src/solver.py", "new_file": True},
            {"new_path": "old.py", "deleted_file": True},
            {"new_path": "src/a_helpers.py", "new_file": True},
        ],
        files={
            "README.md": b"# readme",
            "src/solver.py": b"def solve():\n    return 42\n",
            "src/a_helpers.py": b"def helper():\n    pass\n",
        },
    )
    snapshot = _client(fake).snapshot(REPO)

    assert snapshot.iid == 3
    assert snapshot.included == ("src/a_helpers.py", "src/solver.py", "README.md")
    assert "def solve():" in snapshot.text
    assert "```python" in snapshot.text
    assert "old.py" not in snapshot.text
    compare = next(r for r in fake.seen if r.url.path.endswith("/repository/compare"))
    assert compare.url.params["from"] == "main"
    assert compare.url.params["to"] == HEAD


def test_identity_never_reaches_the_review_text() -> None:
    fake = FakeGitLab(diffs=[{"new_path": "a.py", "new_file": True}], files={"a.py": b"x = 1\n"})
    snapshot = _client(fake).snapshot(REPO)
    assert "hanich12" not in snapshot.text
    assert PROJECT_PATH not in snapshot.text


def test_binary_large_and_over_budget_files_are_listed_not_sent() -> None:
    fake = FakeGitLab(
        diffs=[
            {"new_path": "logo.png", "new_file": True},
            {"new_path": "blob.dat2", "new_file": True},
            {"new_path": "big.py", "new_file": True},
            {"new_path": "small.py", "new_file": True},
        ],
        files={
            "blob.dat2": b"\x00\x01",
            "big.py": b"x" * (gitlab.MAX_FILE_BYTES + 1),
            "small.py": b"y = 2\n",
        },
    )
    snapshot = _client(fake).snapshot(REPO)
    skipped = dict(snapshot.skipped)
    assert skipped == {"logo.png": "binary", "blob.dat2": "binary", "big.py": "too large"}
    assert snapshot.included == ("small.py",)
    assert "Files not included" in snapshot.text

    tight = _client(fake).snapshot(REPO, character_budget=10)
    assert ("small.py", "over the review size limit") in tight.skipped


def test_no_open_merge_request_is_a_refusal() -> None:
    fake = FakeGitLab(merge_requests=[])
    with pytest.raises(gitlab.GitLabError) as raised:
        _client(fake).snapshot(REPO)
    assert raised.value.reason == gitlab.REASON_NO_MERGE_REQUEST


def test_missing_project_is_a_refusal() -> None:
    other = gitlab.RepoSpec(namespace="course/hanichim", username="nobody", repo_name="aaaa")
    with pytest.raises(gitlab.GitLabError) as raised:
        _client(FakeGitLab()).snapshot(other)
    assert raised.value.reason == gitlab.REASON_NO_PROJECT


@pytest.mark.parametrize("status", [401, 403, 500])
def test_gitlab_failures_are_unavailable(status: int) -> None:
    with pytest.raises(gitlab.GitLabError) as raised:
        _client(FakeGitLab(status=status)).snapshot(REPO)
    assert raised.value.reason == gitlab.REASON_UNAVAILABLE


def test_the_open_merge_request_query_filters_by_exercise_branches() -> None:
    fake = FakeGitLab(diffs=[])
    _client(fake).snapshot(REPO)
    listing = next(r for r in fake.seen if r.url.path.endswith("/merge_requests"))
    assert listing.url.params["source_branch"] == "dev"
    assert listing.url.params["target_branch"] == "main"
    assert listing.url.params["state"] == "opened"


def test_a_linked_merge_request_is_used_directly() -> None:
    fake = FakeGitLab(
        merge_requests=[
            {"iid": 3, "title": "old", "sha": HEAD, "source_branch": "dev", "target_branch": "main"},
            {"iid": 8, "title": "redo", "sha": "beef", "source_branch": "redo", "target_branch": "main"},
        ],
        diffs=[],
    )
    text = f"https://gitlab.example/{PROJECT_PATH}/-/merge_requests/8"
    snapshot = _client(fake).snapshot(REPO, text)
    assert snapshot.iid == 8
    assert not any(r.url.path.endswith("/merge_requests") for r in fake.seen)
    assert json.dumps(snapshot.text).count("redo") >= 1
