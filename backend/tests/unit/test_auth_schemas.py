import pytest
from pydantic import ValidationError

from app.modules.auth.schemas import UserRegister

VALID_USER = {
    "name": "Manusha",
    "email": "manusha@example.com",
    "password": "MailQueueDemo@2026",
}


def test_valid_registration_data():
    user = UserRegister(**VALID_USER)

    assert user.name == VALID_USER["name"]
    assert user.email == VALID_USER["email"]


def test_name_normalization():
    user = UserRegister(**{**VALID_USER, "name": "  Manusha  "})

    assert user.name == "Manusha"


def test_email_normalization():
    user = UserRegister(**{**VALID_USER, "email": "MANUSHA@example.com"})

    assert user.email == "manusha@example.com"


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", ""),
        ("name", " "),
        ("name", "A"),
        ("name", "A" * 101),
        ("email", "invalid-email"),
        ("password", "short"),
        ("password", "A" * 129),
    ],
)
def test_invalid_registration_data(field, value):
    data = {**VALID_USER, field: value}

    with pytest.raises(ValidationError) as exc_info:
        UserRegister(**data)

    assert any(error["loc"] == (field,) for error in exc_info.value.errors())


def test_unexpected_fields_are_rejected():
    with pytest.raises(ValidationError):
        UserRegister(
            **VALID_USER,
            is_admin=True,
        )


def test_password_is_masked():
    user = UserRegister(**VALID_USER)

    assert VALID_USER["password"] not in repr(user)
