from unittest.mock import MagicMock

from core.autocheck.utils import create_autocheck_container


def test_ai_callback_hostname_is_routed_to_the_docker_host() -> None:
    client = MagicMock()
    image = MagicMock()
    client.containers.create.return_value.name = "autocheck-test"
    environment = {"HIVE_AI_URL": "https://hive.example/ai/internal", "HIVE_AI_TOKEN": "token"}

    with create_autocheck_container(client, image, environment=environment) as container:
        assert container == "autocheck-test"

    client.containers.create.assert_called_once_with(
        image,
        environment=environment,
        extra_hosts={"hive.example": "host-gateway"},
    )
    client.api.remove_container.assert_called_once_with("autocheck-test", force=True)


def test_ai_callback_ip_is_not_rewritten() -> None:
    client = MagicMock()
    image = MagicMock()
    client.containers.create.return_value.name = "autocheck-test"
    environment = {"HIVE_AI_URL": "https://172.17.0.1"}

    with create_autocheck_container(client, image, environment=environment):
        pass

    client.containers.create.assert_called_once_with(image, environment=environment, extra_hosts=None)
