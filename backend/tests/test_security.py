"""Unit tests for security helpers."""

from __future__ import annotations

from uuid import uuid4

import pytest
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip() -> None:
    hashed = hash_password("CorrectHorseBattery")
    assert hashed != "CorrectHorseBattery"
    assert verify_password("CorrectHorseBattery", hashed)
    assert not verify_password("wrong", hashed)


def test_access_token_roundtrip() -> None:
    user_id = uuid4()
    token = create_access_token(subject=user_id, extra_claims={"email": "a@b.com"})
    payload = decode_access_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["email"] == "a@b.com"
    assert payload["type"] == "access"


def test_invalid_token_raises() -> None:
    with pytest.raises(ValueError):
        decode_access_token("not.a.valid.token")
