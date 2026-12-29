from app.core.dependencies import get_settings
from app.core.settings import Settings


def test_settings_are_not_cached(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "first-key")
    assert get_settings().gemini_api_key == "first-key"

    monkeypatch.setenv("GEMINI_API_KEY", "second-key")
    assert get_settings().gemini_api_key == "second-key"


def test_allowed_cors_origins_parses_comma_separated_values(monkeypatch) -> None:
    assert Settings(_env_file=None).allowed_cors_origins == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    monkeypatch.setenv("CORS_ORIGINS", "https://ragyt.vercel.app, http://localhost:5173 ")
    assert Settings(_env_file=None).allowed_cors_origins == [
        "https://ragyt.vercel.app",
        "http://localhost:5173",
    ]
