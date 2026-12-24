"""The status route may reveal the published demo key, never a key someone chose themselves."""
import pytest
from pydantic import SecretStr

from app.api import auth


class _Settings:
    def __init__(self, key: str, version: str):
        self.operator_key = SecretStr(key)
        self.deployment_version = version


@pytest.mark.parametrize("version", ["dev", "a1b2c3"])
def test_own_key_is_never_returned(monkeypatch, version):
    monkeypatch.setattr(auth, "get_settings", lambda: _Settings("my-private-key", version))
    body = auth.auth_status(x_operator_key=None)
    assert body["dev_key"] is None and body["is_valid"] is False
    assert "my-private-key" not in str(body)
    assert auth.auth_status(x_operator_key="my-private-key")["is_valid"] is True


def test_demo_key_is_offered(monkeypatch):
    monkeypatch.setattr(auth, "get_settings", lambda: _Settings("dev-operator-key", "a1b2c3"))
    assert auth.auth_status(x_operator_key=None)["dev_key"] == "dev-operator-key"


def test_without_a_key_nothing_is_offered(monkeypatch):
    monkeypatch.setattr(auth, "get_settings", lambda: _Settings("", "dev"))
    body = auth.auth_status(x_operator_key=None)
    assert body["writes_enabled"] is False and body["dev_key"] is None
