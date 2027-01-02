from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from app.core.security import (
    DUMMY_PASSWORD_HASH,
    hash_password,
    verify_and_update_password,
    verify_password,
)

TEST_PASSWORD = "MailQueueDemo@2026"


def test_password_is_hashed():
    # Arrange & Act
    hashed_password = hash_password(TEST_PASSWORD)

    # Assert
    assert hashed_password != TEST_PASSWORD
    assert hashed_password.startswith("$argon2id$")


def test_correct_password_verification():
    # Arrange
    hashed_password = hash_password(TEST_PASSWORD)

    # Act & Assert
    assert verify_password(TEST_PASSWORD, hashed_password) is True


def test_incorrect_password_verification():
    # Arrange
    hashed_password = hash_password(TEST_PASSWORD)

    # Act & Assert
    assert (
        verify_password(
            "IncorrectPassword",
            hashed_password,
        )
        is False
    )


def test_same_password_produces_different_hashes():
    # Arrange & Act
    first_hash = hash_password(TEST_PASSWORD)
    second_hash = hash_password(TEST_PASSWORD)

    # Assert
    assert first_hash != second_hash


def test_dummy_password_hash_uses_argon2id():
    assert DUMMY_PASSWORD_HASH.startswith("$argon2id$")


def test_dummy_password_hash_can_be_verified():
    # Arrange
    password = "dummy_password"

    # Act
    result = verify_password(password, DUMMY_PASSWORD_HASH)

    # Assert
    assert result is True


def test_current_password_hash_requires_no_update():
    # Arrange
    hashed_password = hash_password(TEST_PASSWORD)

    # Act
    is_valid, updated_hash = verify_and_update_password(
        TEST_PASSWORD,
        hashed_password,
    )

    # Assert
    assert is_valid is True
    assert updated_hash is None


def test_incorrect_password_does_not_trigger_rehash():
    # Arrange
    hashed_password = hash_password(TEST_PASSWORD)

    # Act
    is_valid, updated_hash = verify_and_update_password(
        "IncorrectPassword",
        hashed_password,
    )

    # Assert
    assert is_valid is False
    assert updated_hash is None


def test_outdated_password_hash_is_upgraded():
    # Arrange
    old_hasher = PasswordHash(
        (
            Argon2Hasher(
                time_cost=1,
                memory_cost=8192,
                parallelism=1,
            ),
        )
    )

    old_hash = old_hasher.hash(TEST_PASSWORD)

    # Act
    is_valid, updated_hash = verify_and_update_password(
        TEST_PASSWORD,
        old_hash,
    )

    # Assert: Old hash is successfully upgraded
    assert is_valid is True
    assert updated_hash is not None
    assert updated_hash.startswith("$argon2id$")
    assert updated_hash != old_hash

    # Assert: Updated hash verifies the original password
    assert verify_password(TEST_PASSWORD, updated_hash) is True

    # Assert: Updated hash does not require another upgrade
    is_valid, next_hash = verify_and_update_password(
        TEST_PASSWORD,
        updated_hash,
    )

    assert is_valid is True
    assert next_hash is None
