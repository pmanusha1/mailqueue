from app.core.security import hash_password, verify_password

TEST_PASSWORD = "MailQueueDemo@2026"


def test_password_is_hashed():
    hashed_password = hash_password(TEST_PASSWORD)

    assert hashed_password != TEST_PASSWORD
    assert hashed_password.startswith("$argon2id$")


def test_correct_password_verification():
    hashed_password = hash_password(TEST_PASSWORD)

    assert verify_password(TEST_PASSWORD, hashed_password)


def test_incorrect_password_verification():
    hashed_password = hash_password(TEST_PASSWORD)

    assert not verify_password(
        "IncorrectPassword",
        hashed_password,
    )


def test_same_password_produces_different_hashes():
    first_hash = hash_password(TEST_PASSWORD)
    second_hash = hash_password(TEST_PASSWORD)

    assert first_hash != second_hash
