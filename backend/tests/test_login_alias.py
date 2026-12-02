import pytest
from pydantic import ValidationError

from app.api.auth_models import LoginInput


def test_alias_disabled_by_default(monkeypatch):
    monkeypatch.delenv('LOGIN_ALIAS_DOMAIN', raising=False)
    with pytest.raises(ValidationError):
        LoginInput(email='admin', password='admin')


def test_alias_completes_bare_username_only(monkeypatch):
    monkeypatch.setenv('LOGIN_ALIAS_DOMAIN', 'example.com')
    assert LoginInput(email='Admin', password='admin').email == 'admin@example.com'
    assert LoginInput(email='ana@empresa.com', password='x').email == 'ana@empresa.com'
