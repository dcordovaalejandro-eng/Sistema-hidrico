import pytest
from pydantic import ValidationError

from app.api.auth_models import PasswordInput, RegistroInput
from app.api.invitations import RecoveryInput


def test_password_policy_accepts_eight_characters():
    RegistroInput(nombre='Prueba', email='prueba@example.com', password='12345678')
    PasswordInput(password_actual='actual', password_nueva='12345678')
    RecoveryInput(token='x' * 32, password_nueva='12345678')


@pytest.mark.parametrize('model,payload', [
    (RegistroInput, {'nombre': 'Prueba', 'email': 'prueba@example.com', 'password': '1234567'}),
    (PasswordInput, {'password_actual': 'actual', 'password_nueva': '1234567'}),
    (RecoveryInput, {'token': 'x' * 32, 'password_nueva': '1234567'}),
])
def test_password_policy_rejects_seven_characters(model, payload):
    with pytest.raises(ValidationError):
        model(**payload)
