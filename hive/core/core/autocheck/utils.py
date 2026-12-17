import io
import json
import tarfile
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from ipaddress import ip_address
from typing import Any
from urllib.parse import urlsplit

import docker
from docker.models.images import Image


def _ai_callback_extra_hosts(environment: Mapping[str, str] | None) -> dict[str, str] | None:
    """Route the configured Hive callback hostname to the Docker host.

    Autocheck containers use Docker's default bridge. A deployment hostname may
    resolve to an external or otherwise unreachable address there, while Hive is
    available at the bridge gateway. Keep IP URLs unchanged because they already
    express the intended route explicitly.
    """
    callback_url = environment.get("HIVE_AI_URL") if environment else None
    hostname = urlsplit(callback_url).hostname if callback_url else None
    if not hostname:
        return None
    try:
        ip_address(hostname)
    except ValueError:
        return {hostname: "host-gateway"}
    return None


@contextmanager
def create_autocheck_container(
    client: docker.DockerClient,
    image: Image,
    *,
    environment: Mapping[str, str] | None = None,
) -> Iterator[str]:
    """Creates a container for running the checks

    Args:
        client (docker.DockerClient): The docker client
        image (Image): The image to run

    Yields:
        str: Container name
    """
    container = None
    try:
        container = client.containers.create(
            image,
            environment=environment,
            extra_hosts=_ai_callback_extra_hosts(environment),
        ).name  # type: ignore[call-arg]
        yield container
    finally:
        if container:
            client.api.remove_container(container, force=True)


def tar(data: dict[str, Any]) -> bytes:
    """Saves a dict into a tar as input.json

    Args:
        data (dict[str, Any]): The dict to save

    Returns:
        bytes: Tarred file
    """
    parsed_data = json.dumps(data).encode("utf8")
    info = tarfile.TarInfo(name="input.json")
    info.size = len(parsed_data)

    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w:gz") as tar:
        tar.addfile(info, io.BytesIO(parsed_data))

    return archive.getvalue()


def untar(stream: list[bytes]) -> Any:
    """Reads json data from output.json in a tar file.

    Args:
        stream (_type_): The data stream

    Returns:
        bytes: decoded json
    """
    file_obj = io.BytesIO()
    for i in stream:
        file_obj.write(i)
    file_obj.seek(0)
    with tarfile.open(mode="r", fileobj=file_obj) as tar:
        try:
            file_content = tar.extractfile("output.json")
        except KeyError:
            raise FileNotFoundError("/mnt/autocheck/output.json file did not exist") from None
        if not file_content:
            raise FileNotFoundError("/mnt/autocheck/output.json file was empty")
        data = file_content.read()
        return json.loads(data)
