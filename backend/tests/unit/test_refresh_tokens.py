import base64
import re

from app.core.security import (
    generate_refresh_token,
    hash_refresh_token,
)

# ============================================================
# Refresh token generation tests
# ============================================================


def test_refresh_token_is_non_empty_string():
    # Act
    token = generate_refresh_token()

    # Assert
    assert isinstance(token, str)
    assert len(token) > 0


def test_refresh_token_is_url_safe():
    # Act
    token = generate_refresh_token()

    # Assert
    assert (
        re.fullmatch(
            r"[A-Za-z0-9_-]+",
            token,
        )
        is not None
    )


def test_refresh_token_contains_32_random_bytes():
    # Act
    token = generate_refresh_token()

    # Restore Base64 padding
    padding = "=" * (-len(token) % 4)

    decoded_token = base64.urlsafe_b64decode(token + padding)

    # Assert
    assert len(token) == 43
    assert len(decoded_token) == 32


def test_generated_refresh_tokens_are_unique():
    # Arrange
    token_count = 1000

    # Act
    tokens = {generate_refresh_token() for _ in range(token_count)}

    # Assert
    assert len(tokens) == token_count


# ============================================================
# Refresh token hashing tests
# ============================================================


def test_refresh_token_hash_is_valid_sha256_hex():
    # Arrange
    token = generate_refresh_token()

    # Act
    token_hash = hash_refresh_token(token)

    # Assert
    assert isinstance(token_hash, str)
    assert len(token_hash) == 64

    assert (
        re.fullmatch(
            r"[a-f0-9]{64}",
            token_hash,
        )
        is not None
    )


def test_refresh_token_hash_is_deterministic():
    # Arrange
    token = generate_refresh_token()

    # Act
    first_hash = hash_refresh_token(token)
    second_hash = hash_refresh_token(token)

    # Assert
    assert first_hash == second_hash


def test_different_refresh_tokens_produce_different_hashes():
    # Arrange
    first_token = "first-test-refresh-token"
    second_token = "second-test-refresh-token"

    # Act
    first_hash = hash_refresh_token(first_token)
    second_hash = hash_refresh_token(second_token)

    # Assert
    assert first_hash != second_hash


def test_refresh_token_hash_differs_from_plaintext():
    # Arrange
    token = generate_refresh_token()

    # Act
    token_hash = hash_refresh_token(token)

    # Assert
    assert token_hash != token


def test_refresh_token_hash_matches_known_sha256_digest():
    # Arrange
    token = "abc"

    expected_hash = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"

    # Act
    actual_hash = hash_refresh_token(token)

    # Assert
    assert actual_hash == expected_hash
