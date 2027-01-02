import pytest
from pydantic import ValidationError

from app.modules.auth.schemas import (
    TokenResponse,
    UserLogin,
    UserRegister,
)

# ============================================================
# Test data
# ============================================================


VALID_USER = {
    "name": "Manusha",
    "email": "manusha@example.com",
    "password": "MailQueueDemo@2026",
}

VALID_LOGIN = {
    "email": "manusha@example.com",
    "password": "MailQueueDemo@2026",
}

VALID_TOKEN_RESPONSE = {
    "access_token": "sample-access-token",
    "token_type": "bearer",
    "expires_in": 900,
}


# ============================================================
# UserRegister schema tests
# ============================================================


def test_valid_registration_data():
    # Arrange & Act
    user = UserRegister(**VALID_USER)

    # Assert
    assert user.name == VALID_USER["name"]
    assert user.email == VALID_USER["email"]
    assert user.password.get_secret_value() == VALID_USER["password"]


def test_registration_name_is_trimmed():
    # Arrange
    data = {
        **VALID_USER,
        "name": "  Manusha  ",
    }

    # Act
    user = UserRegister(**data)

    # Assert
    assert user.name == "Manusha"


def test_registration_email_is_normalized():
    # Arrange
    data = {
        **VALID_USER,
        "email": "MANUSHA@Example.COM",
    }

    # Act
    user = UserRegister(**data)

    # Assert
    assert user.email == "manusha@example.com"


@pytest.mark.parametrize(
    "invalid_name",
    [
        "",
        "   ",
        "A",
        "a" * 101,
    ],
)
def test_registration_rejects_invalid_name(invalid_name):
    # Arrange
    data = {
        **VALID_USER,
        "name": invalid_name,
    }

    # Act & Assert
    with pytest.raises(ValidationError):
        UserRegister(**data)


def test_registration_rejects_invalid_email():
    # Arrange
    data = {
        **VALID_USER,
        "email": "invalid-email",
    }

    # Act & Assert
    with pytest.raises(ValidationError):
        UserRegister(**data)


@pytest.mark.parametrize(
    "invalid_password",
    [
        "short",
        "a" * 129,
    ],
)
def test_registration_rejects_invalid_password(
    invalid_password,
):
    # Arrange
    data = {
        **VALID_USER,
        "password": invalid_password,
    }

    # Act & Assert
    with pytest.raises(ValidationError):
        UserRegister(**data)


def test_registration_rejects_unexpected_fields():
    # Arrange
    data = {
        **VALID_USER,
        "is_admin": True,
    }

    # Act & Assert
    with pytest.raises(ValidationError):
        UserRegister(**data)


def test_registration_password_is_masked():
    # Arrange
    user = UserRegister(**VALID_USER)

    # Act
    representation = repr(user)

    # Assert
    assert VALID_USER["password"] not in representation


# ============================================================
# UserLogin schema tests
# ============================================================


def test_valid_login_credentials():
    # Arrange & Act
    login = UserLogin(**VALID_LOGIN)

    # Assert
    assert login.email == VALID_LOGIN["email"]
    assert login.password.get_secret_value() == VALID_LOGIN["password"]


def test_login_email_is_normalized():
    # Arrange
    data = {
        **VALID_LOGIN,
        "email": "MANUSHA@Example.COM",
    }

    # Act
    login = UserLogin(**data)

    # Assert
    assert login.email == "manusha@example.com"


def test_login_accepts_short_password():
    # Arrange
    data = {
        **VALID_LOGIN,
        "password": "abc",
    }

    # Act
    login = UserLogin(**data)

    # Assert
    assert login.password.get_secret_value() == "abc"


def test_login_preserves_password_whitespace():
    # Arrange
    password = "  MailQueueDemo@2026  "

    data = {
        **VALID_LOGIN,
        "password": password,
    }

    # Act
    login = UserLogin(**data)

    # Assert
    assert login.password.get_secret_value() == password


@pytest.mark.parametrize(
    ("field", "invalid_value"),
    [
        ("email", "invalid-email"),
        ("password", ""),
        ("password", "a" * 129),
    ],
)
def test_login_rejects_invalid_fields(field, invalid_value):
    # Arrange
    data = {
        **VALID_LOGIN,
        field: invalid_value,
    }

    # Act & Assert
    with pytest.raises(ValidationError) as exc_info:
        UserLogin(**data)

    assert any(error["loc"] == (field,) for error in exc_info.value.errors())


def test_login_rejects_unexpected_fields():
    # Arrange
    data = {
        **VALID_LOGIN,
        "is_admin": True,
    }

    # Act & Assert
    with pytest.raises(ValidationError) as exc_info:
        UserLogin(**data)

    assert any(
        error["type"] == "extra_forbidden" and error["loc"] == ("is_admin",)
        for error in exc_info.value.errors()
    )


def test_login_password_is_masked():
    # Arrange
    login = UserLogin(**VALID_LOGIN)

    # Act
    representation = repr(login)

    # Assert
    assert VALID_LOGIN["password"] not in representation


# ============================================================
# TokenResponse schema tests
# ============================================================


def test_valid_token_response():
    # Arrange & Act
    response = TokenResponse(**VALID_TOKEN_RESPONSE)

    # Assert
    assert response.access_token == VALID_TOKEN_RESPONSE["access_token"]
    assert response.token_type == "bearer"
    assert response.expires_in == 900


def test_token_response_defaults_to_bearer():
    # Arrange
    data = VALID_TOKEN_RESPONSE.copy()
    data.pop("token_type")

    # Act
    response = TokenResponse(**data)

    # Assert
    assert response.token_type == "bearer"


@pytest.mark.parametrize(
    ("field", "invalid_value"),
    [
        ("token_type", "refresh"),
        ("access_token", ""),
        ("expires_in", 0),
        ("expires_in", -100),
    ],
)
def test_token_response_rejects_invalid_fields(
    field,
    invalid_value,
):
    # Arrange
    data = {
        **VALID_TOKEN_RESPONSE,
        field: invalid_value,
    }

    # Act & Assert
    with pytest.raises(ValidationError) as exc_info:
        TokenResponse(**data)

    assert any(error["loc"] == (field,) for error in exc_info.value.errors())
