import pytest
from pydantic import ValidationError

from quest_board.config import ApiDatabaseSettings, OwnerDatabaseSettings


@pytest.fixture(autouse=True)
def _environment(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_API_PASSWORD", "p@ss/word:1")
    monkeypatch.setenv("POSTGRES_OWNER_PASSWORD", "owner-password")
    # Present in infra/.env, but none of the application's business.
    monkeypatch.setenv("POSTGRES_USER", "postgres")
    monkeypatch.setenv("POSTGRES_PASSWORD", "superuser-password")


def test_each_user_has_its_own_password() -> None:
    api = ApiDatabaseSettings(_env_file=None).url  # pyright: ignore[reportCallIssue]
    owner = OwnerDatabaseSettings(_env_file=None).url  # pyright: ignore[reportCallIssue]

    assert (api.username, api.password) == ("quest_board_api", "p@ss/word:1")
    assert (owner.username, owner.password) == ("quest_board_owner", "owner-password")
    assert api.host == "db"
    assert "p%40ss%2Fword%3A1@db" in api.render_as_string(hide_password=False)


def test_password_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("POSTGRES_API_PASSWORD")

    with pytest.raises(ValidationError, match="api_password"):
        ApiDatabaseSettings(_env_file=None)  # pyright: ignore[reportCallIssue]


def test_password_is_not_printed() -> None:
    settings = ApiDatabaseSettings(_env_file=None)  # pyright: ignore[reportCallIssue]

    assert "p@ss" not in repr(settings)
    assert "p@ss" not in str(settings.url)
