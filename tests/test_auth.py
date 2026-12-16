
from app.services.auth_service import (
    generate_api_key,
    hash_api_key,
    verify_api_key
)


def test_api_key_generation_and_verification():
    api_key = generate_api_key()

    assert api_key
    assert len(api_key) > 30

    stored_hash = hash_api_key(api_key)

    assert len(stored_hash) == 64
    assert api_key != stored_hash

    assert verify_api_key(api_key, stored_hash)


def test_invalid_api_key_is_rejected():
    api_key = generate_api_key()
    stored_hash = hash_api_key(api_key)

    assert not verify_api_key(
        "incorrect-api-key",
        stored_hash
    )
