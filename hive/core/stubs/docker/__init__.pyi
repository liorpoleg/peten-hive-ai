from typing import Any

from .errors import NotFound
from .models.images import Image, Images

class Container:
    name: str

class Containers:
    def create(self, image: Image) -> Container: ...

class API:
    @staticmethod
    def get_archive(container: str, path: str) -> tuple[list[bytes], dict[str, Any]]: ...
    @staticmethod
    def put_archive(container: str, path: str, data: bytes) -> None: ...
    @staticmethod
    def start(container: str) -> None: ...
    @staticmethod
    def wait(container: str) -> None: ...
    @staticmethod
    def remove_container(container: str, force: bool) -> None: ...
    @staticmethod
    def logs(container: str) -> bytes: ...

class DockerClient:
    def __init__(self, base_url: str) -> None: ...
    images: Images
    containers: Containers
    api: API
