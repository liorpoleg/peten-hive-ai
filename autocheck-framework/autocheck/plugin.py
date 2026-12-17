import base64
from collections.abc import Generator
import contextlib
from pathlib import Path
import patoolib
import pytest
from _pytest import nodes
from _pytest.python import Module
from _pytest.terminal import TerminalReporter
import shutil

from autocheck.autocheck import write_output
import autocheck.default_tests
from autocheck.exercise import Exercise
from autocheck.fixtures import __temp_directory
from autocheck.fixtures import *
from autocheck.gitlab_client.gitlab_client import GitlabClient
from autocheck.input import AutocheckInput
from autocheck.settings import settings


def clone_tests_repository(
    gitlab_host: str,
    gitlab_token: str,
    repository_url: str,
    repository_ref: str,
    dst_path: Path,
) -> None:
    segel_gitlab_client = GitlabClient(gitlab_host, gitlab_token)
    segel_gitlab_client.clone(repository_url, dst_path, repository_ref)


@contextlib.contextmanager
def copy_file(src: Path, dst: Path) -> Generator[None, None, None]:
    shutil.copyfile(src, dst)
    yield
    dst.unlink()


@pytest.hookimpl()
def pytest_sessionstart(session: pytest.Session) -> None:
    session.tests_repo = contextlib.nullcontext()
    session.tests_repo.__enter__()

    session.directory_context = contextlib.nullcontext()
    session.directory_context.__enter__()

    if settings.clone_segel_repo:
        session.tests_repo = tempfile.TemporaryDirectory(suffix="___test_files")
        tests_repo = Path(session.tests_repo.__enter__())
        clone_tests_repository(
            settings.segel_gitlab_host,
            settings.segel_gitlab_token,
            settings.tests_repository_url,
            settings.tests_repository_ref,
            tests_repo,
        )

        session.directory_context = contextlib.chdir(tests_repo)
        session.directory_context.__enter__()

        # Change the import path to be our new temp dir
        session.config.args[:] = [str(tests_repo)]

        # Make pytest truly believe it was initially run from our temp dir (otherwise things look funny or don't work properly)
        session.path = tests_repo
        session.config._rootpath = tests_repo
        session.config.pluginmanager._confcutdir = tests_repo
        session.config.invocation_params = pytest.Config.InvocationParams(
            dir=tests_repo, args=session.config.args, plugins=session.config.invocation_params.plugins
        )
    
    session.copied_files = [
        copy_file(src=Path(autocheck.default_tests.__file__), dst=Path("default_tests.py")),
    ]
    for file in session.copied_files:
        file.__enter__()


# Copied from pytest source code and edited to always approve specific files
@pytest.hookimpl
def pytest_collect_file(file_path: Path, parent: nodes.Collector) -> Module | None:
    ALWAYS_COLLECT: list[str] = [
        "default_tests.py",
    ]

    if file_path.name in ALWAYS_COLLECT:
        ihook = parent.session.gethookproxy(file_path)
        module: Module = ihook.pytest_pycollect_makemodule(
            module_path=file_path, parent=parent
        )
        return module
    return None


@pytest.hookimpl()
def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    with contextlib.ExitStack() as exit_stack:
        exit_stack.push(session.tests_repo)
        exit_stack.push(session.directory_context)
        for file in session.copied_files:
            exit_stack.push(file)


@pytest.hookimpl()
def pytest_collection_modifyitems(session: pytest.Session, config: pytest.Config, items: list[pytest.Item]) -> None:
    autocheck_input = get_autocheck_input()
    exercise = autocheck_input.exercise
    if exercise is None:
        if settings.hive_url is None:
            raise ValueError(
                "Hive did not embed exercise context and HIVE_URL is not configured",
            )
        exercise = HiveClient(settings.hive_url).get_exercise_by_assignment_id(
            autocheck_input.assignment_id,
        )

    if autocheck_input.autocheck_tests is None:
        exercise_test_metadata = get_exercise_test_metadata(exercise)
        tests = set(exercise_test_metadata.tests)
    else:
        tests = set(autocheck_input.autocheck_tests)
    tests.update(autocheck_input.additional_autocheck_tests)
    chosen: list[pytest.Item] = []
    for item in items:
        # The first name listed is the "Session" Collector - it has no name
        # The second name listed is the testing rootdir - we do not keep it in our exercise's metadata
        item_names = [name for name in item.listnames()[2:]]
        function_name = item_names[-1]
        module_path_options = {option.as_posix() for option in Path(*item_names).parents if option != Path(".")}
        module_path_options.add(max(module_path_options) + f"::{function_name}")
        if module_path_options.intersection(tests):
            chosen.append(item)

    session.items = chosen
    session.testscollected = len(chosen)
    
    terminal_reporter: TerminalReporter | None = session.config.pluginmanager.get_plugin("terminalreporter")
    if terminal_reporter is not None:
        terminal_reporter._numcollected = session.testscollected


@pytest.fixture(scope="session")
def _save_input_file(
    autocheck_input: AutocheckInput,
    original_file_path: Path | None,
) -> None:
    if not original_file_path or not autocheck_input.file:
        return

    original_file_path.parent.mkdir(parents=True, exist_ok=True)

    content = base64.b64decode(autocheck_input.file)
    original_file_path.write_bytes(content)


@pytest.fixture(scope="session")
def _extract_file_to_disk(
    original_file_path: Path,
    extracted_path: Path | None,
    _save_input_file: None,
) -> None:
    if not extracted_path:
        # Not an archive or no file submitted
        return

    extracted_path.mkdir(parents=True, exist_ok=True)
    patoolib.extract_archive(str(original_file_path), outdir=str(extracted_path))


@pytest.fixture(scope="session", autouse=True)
def _setup_teardown(
    _extract_file_to_disk: None,
    exercise: Exercise,
) -> Generator[None, None, None]:
    yield
    write_output(exercise)
