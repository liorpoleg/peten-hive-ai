#!/usr/bin/env python3
import argparse
import inspect
import os
import subprocess
import sys
import traceback
from pathlib import Path
from types import FunctionType
from typing import Any, Literal, overload

BASE_COMMAND = "docker compose"
AI_COMPOSE_FILE = "docker-compose.ai.yaml"
AI_REPORTING_COMMANDS = frozenset({"init", "start", "up", "restart", "update"})


def chdir_to_project_root() -> None:
    project_root = Path(__file__).resolve().parent
    os.chdir(project_root)


@overload
def exec(command: str, output: Literal[True] = ...) -> bytes: ...
@overload
def exec(command: str, output: Literal[False]) -> None: ...
@overload
def exec(command: str, output: bool) -> bytes | None: ...


def exec(command: str, output: bool = True) -> Any:
    """Executes a command, conditionally returning or printing its stdout

    Args:
        command (str): The command
        output (bool): If true, will return the output. If false, will print it.

    Returns:
        None | bytes: the output if requested
    """
    print(f"\033[32m{command}\033[m")
    try:
        if output:
            return subprocess.check_output(command, shell=True)
        else:
            subprocess.check_call(command, shell=True)
            return None
    except subprocess.CalledProcessError as e:
        traceback.print_exc(file=sys.stderr)
        exit(e.returncode)


def get_methods(cls: Any) -> list[tuple[str, FunctionType]]:
    """Gets all the methods of a class

    Args:
        cls (Any): the class

    Returns:
        list[tuple[str, FunctionType]]: a list of tuples of method names and the methods themselves
    """
    return [
        (command, method)
        for command, method in inspect.getmembers(cls, predicate=inspect.isfunction)
        if not command.startswith("_")
    ]


def get_args(method: FunctionType) -> list[inspect.Parameter]:
    """Gets the arg names for a class method

    Args:
        method (FunctionType): the method

    Returns:
        list[Parameter]: arguments (except for self)
    """
    return [
        arg
        for arg in inspect.signature(method).parameters.values()
        if arg.name != "self"
    ]


def report_ai_endpoints() -> None:
    """Say where the AI surfaces are, once they exist.

    Module-level rather than a method because get_methods() turns every public method
    on Base into a subcommand, and reaching into a private one from main() would be a
    lint suppression waiting to happen.
    """
    host = os.environ.get("HIVE_HOSTNAME", "https://localhost")
    print(
        f"\n\033[32mAI enabled.\033[m\n"
        f"  staff UI   {host}/ai/      (Segel and up; nginx 403s a hanich)\n"
        f"  MCP        {host}/mcp      (bearer token shown at {host}/ai/mcp)\n"
        f"\nThe staff-only collective rubric preview defaults on. Nothing AI-generated\n"
        f"is student-visible until staff enable automatic checking at {host}/ai/settings."
    )


class Base:
    _extra = ""
    _should_build_deps_in_update = True

    # Compose files used when --ai is given. Spelled out in full because passing any
    # -f disables Compose's implicit loading of docker-compose.override.yaml, so an
    # env that relies on that file has to name it here or silently lose it.
    _ai_compose_files = ("docker-compose.yaml", AI_COMPOSE_FILE)

    def __init__(self, ai: bool = False) -> None:
        self.ai = ai
        extra = (
            " ".join(f"-f {name}" for name in self._ai_compose_files)
            if ai
            else self._extra
        )
        self._command = " ".join(filter(None, [BASE_COMMAND, extra]))

    def _base_run(self, docker_command) -> None:
        exec(f"{BASE_COMMAND} {docker_command}", False)

    @overload
    def _run(self, docker_command: str, output: Literal[True] = ...) -> bytes: ...
    @overload
    def _run(self, docker_command: str, output: Literal[False]) -> None: ...

    def _run(self, docker_command, output=False):
        return exec(f"{self._command} {docker_command}", output)

    def _require_ai_sources(self) -> None:
        """Fail early and legibly if an AI build context is missing.

        Both the sidecar and the MCP server are sibling checkouts. Without this the
        failure surfaces as a Docker build error naming a path the reader has no
        reason to recognise.
        """
        for env_var, default, url in (
            ("HIVE_AI_BUILD_CONTEXT", "../hive-ai", "https://github.com/iboros445/hive-ai"),
            ("HIVE_MCP_BUILD_CONTEXT", "../hive-ai-mcp", "https://github.com/iboros445/hive-ai-mcp"),
        ):
            context = Path(os.environ.get(env_var, default))
            if not context.is_dir():
                print(
                    f"\033[31m--ai needs sources at {context.resolve()}, which is not "
                    "there.\033[m\n"
                    f"Clone it beside this repository, or point {env_var} at it:\n"
                    f"    git clone {url} {default}",
                    file=sys.stderr,
                )
                exit(1)

    def build(self, services: Literal["", "core", "frontend"] = "") -> None:
        if self.ai:
            self._require_ai_sources()
        self._run(f"build {services}")

    def up(self, services: Literal["", "core", "frontend"] = "") -> None:
        self._run(f"up -d {services}")

    def down(self) -> None:
        self._run("down")

    def start(self) -> None:
        self.build()
        self.up()

    def restart(self) -> None:
        self.down()
        self.up()

    def update(self) -> None:
        if self._should_build_deps_in_update:
            self.build_deps()
        self.start()
        self.rebuild_powersync()

        self._run("exec core python manage.py migrate")
        self._run("exec core python manage.py collectstatic --noinput")
        self._run("exec database sh /update.sh")

    def init(self) -> None:
        self.update()
        self._run("exec core python manage.py service_accounts")
        self._run("exec core python manage.py load_tags")
        self._run("exec core python manage.py load_event_tags")
        self._run("exec core python manage.py load_event_categories")
        self._run("exec core python manage.py createsuperuser")
        self._run("exec core python manage.py load_programs")

    def generate_api(self) -> None:
        raise NotImplementedError("Generate API is only available in DEV mode")

    def backup_db(self, filename: str) -> None:
        output = self._run("exec database pg_dumpall", output=True)
        with open(filename, "wb") as f:
            f.write(output)

    def load_db(self, filename: str) -> None:
        self._run(f"cp {filename} database:{filename}")
        self._run(f"exec database psql -f {filename}")

    def save_to_disk(self) -> None:
        self._run("exec core python manage.py save_to_disk")

    def build_deps(self) -> None:
        self._base_run("-f docker-compose-dependencies.yaml build")

    def rebuild_powersync(self) -> None:
        """Rebuild and recreate the PowerSync container (required after stream changes)."""
        self._run("build powersync")
        self._run("up -d --force-recreate powersync")

    def compact_powersync(self) -> None:
        """Manually trigger a PowerSync bucket compaction (also runs daily at 03:00 via hive-cron)."""
        self._run("run --rm powersync compact")

    def e2e_test(self) -> None:
        """Run PowerSync end-to-end integration tests."""
        self.rebuild_powersync()
        self._run("exec -T core python manage.py e2e_db")
        self._run("exec frontend yarn test")


class Dev(Base):
    # Dev normally passes no -f at all and lets Compose pick up docker-compose.yaml
    # plus docker-compose.override.yaml on its own. Naming files re-enables neither,
    # so the override has to be listed explicitly or dev loses its bind mounts.
    _ai_compose_files = (
        "docker-compose.yaml",
        "docker-compose.override.yaml",
        AI_COMPOSE_FILE,
    )

    def init(self) -> None:
        super().init()
        self._run("run --rm frontend yarn")
        self.start()
        self._run(
            "exec --env EAGER_TASKS_FOR_DUMMY=True core python manage.py dummy_db"
        )

    def generate_api(self) -> None:
        # Generate the spec on the backend
        self._run(
            "exec core python3 -Xfrozen_modules=off manage.py spectacular --file /tmp/core.yaml"
        )

        # Get it to host FS
        self._run("cp core:/tmp/core.yaml api/core.yaml")

        # Get it to frontend FS
        self._run("cp api/core.yaml frontend:/core.yaml")

        # Generate frontend api
        self._run(
            "exec frontend env NODE_OPTIONS='--no-deprecation' yarn orval --project core"
        )


class Prod(Base):
    _extra = "-f docker-compose.yaml"
    _should_build_deps_in_update = False


def parseargs() -> dict[str, Any]:
    envs = {
        "prod": Prod,
        "dev": Dev,
    }

    parser = argparse.ArgumentParser(description="Manage hive")

    subparsers = parser.add_subparsers(
        dest="command", help="command to run", required=True
    )

    for command, method in get_methods(Base):
        subparser = subparsers.add_parser(command)
        for arg in get_args(method):
            argument_kwargs = {}
            if arg.default is inspect._empty:
                argument_kwargs["required"] = True
            else:
                argument_kwargs["default"] = arg.default

            subparser.add_argument(
                f"--{arg.name}", help=str(arg.annotation), **argument_kwargs
            )

    parser.add_argument(
        "--env",
        default="prod",
        choices=envs.keys(),
        help="select env (default: %(default)s).",
    )

    parser.add_argument(
        "--ai",
        action="store_true",
        help=(
            f"run an AI-enabled instance: adds {AI_COMPOSE_FILE}, which brings up the "
            "AI sidecar and the MCP server behind /ai/ and /mcp. Without it the stack "
            "is byte-for-byte upstream Hive."
        ),
    )

    args = parser.parse_args()
    args.env = envs[args.env](ai=args.ai)
    return vars(args)


def main() -> None:
    chdir_to_project_root()

    args = parseargs()

    env = args.pop("env")
    command = args.pop("command")
    # Already applied when the env was constructed; the command methods take no such arg.
    args.pop("ai", None)

    getattr(env, command)(**args)

    if env.ai and command in AI_REPORTING_COMMANDS:
        report_ai_endpoints()


if __name__ == "__main__":
    main()
