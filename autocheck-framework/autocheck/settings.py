from dotenv import find_dotenv, load_dotenv
from enum import StrEnum, auto
import logging
from pathlib import Path
from typing import Annotated

from pydantic import HttpUrl, StringConstraints
from pydantic_settings import BaseSettings


class HanichRepositoryBranchType(StrEnum):
    WORK = auto()
    BASE = auto()


class Settings(BaseSettings):
    segel_gitlab_host: str = ""
    segel_gitlab_token: str = ""
    clone_segel_repo: bool = True

    hanich_gitlab_host: str = ""
    hanich_gitlab_token: str = ""
    hanich_repository_path: Path | None = None

    tests_repository_url: str = ""
    tests_repository_ref: str = ""

    hive_url: HttpUrl | None = None
    setup_hive_mock: bool = False

    hive_input_json_path: Path = Path("/mnt/autocheck/input.json")
    hive_output_json_path: Path = Path("/mnt/autocheck/output.json")

    hanich_repository_url_exercise_field_name: str = "repository_url"
    hanich_repository_branch_name: str = "dev"
    hanich_repository_branch_type: HanichRepositoryBranchType | None = None
    """Branch will be set from `on_creation_data` according to the type."""

    logging_level: Annotated[str, StringConstraints(to_upper=True)] = "WARNING"


load_dotenv(dotenv_path=find_dotenv(usecwd=True))
settings = Settings()
logging.basicConfig(level=int(getattr(logging, settings.logging_level)))
