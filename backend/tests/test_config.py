"""Config parsing tests."""

from __future__ import annotations

import os

from app.core.config import Settings, clear_settings_cache


def test_cors_origins_csv(monkeypatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://a.example,http://b.example")
    clear_settings_cache()
    settings = Settings()
    assert settings.cors_origins == ["http://a.example", "http://b.example"]


def test_match_weights_property() -> None:
    clear_settings_cache()
    settings = Settings(
        jwt_secret_key="test-secret-key-32chars-minimum!!",
    )
    weights = settings.match_weights
    assert abs(sum(weights.values()) - 1.0) < 1e-9


def test_is_production(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-32chars-minimum!!")
    clear_settings_cache()
    assert Settings().is_production is True
    os.environ["APP_ENV"] = "test"
    clear_settings_cache()
