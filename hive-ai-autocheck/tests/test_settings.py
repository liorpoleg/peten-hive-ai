from pathlib import Path
from unittest.mock import patch

from hive_ai_autocheck.settings import AISettings


def test_system_trust_is_the_default() -> None:
    assert AISettings(_env_file=None).verify is True


def test_ca_bundle_path_remains_supported() -> None:
    assert AISettings(_env_file=None, ca_bundle=Path("/private/ca.pem")).verify == "/private/ca.pem"


def test_injected_ca_is_added_to_a_default_ssl_context() -> None:
    context = object()
    with patch("hive_ai_autocheck.settings.ssl.create_default_context", return_value=context) as create_context:
        verify = AISettings(_env_file=None, ca_pem="private CA PEM").verify

    assert verify is context
    create_context.assert_called_once_with(cadata="private CA PEM")
