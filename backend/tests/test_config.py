import pytest
from pydantic import ValidationError

from quest_board.config import DatabaseSettings


def test_database_settings_come_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss/word:1")

    url = DatabaseSettings(_env_file=None).url  # pyright: ignore[reportCallIssue]

    assert url.host == "db"
    assert url.password == "p@ss/word:1"
    assert "p%40ss%2Fword%3A1@db" in url.render_as_string(hide_password=False)


def test_database_password_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)

    with pytest.raises(ValidationError, match="password"):
        DatabaseSettings(_env_file=None)  # pyright: ignore[reportCallIssue]


def test_database_password_is_not_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-password")

    settings = DatabaseSettings(_env_file=None)  # pyright: ignore[reportCallIssue]

    assert "test-password" not in repr(settings)
    assert "test-password" not in str(settings.url)
