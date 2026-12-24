from abc import abstractmethod
from typing import ClassVar

from pydantic import PositiveFloat, PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class DatabaseSettings(BaseSettings):
    """Connection to PostgreSQL, read from POSTGRES_HOST, POSTGRES_DB etc.

    There are two users with different rights, see the subclasses. infra/db/roles.sql
    creates them, their names must match.

    The names and defaults match infra/compose.yaml. For local development the values
    come from infra/.env (relative to backend/), so they exist only once. In a container
    that file does not exist, there Compose sets the environment variables.
    """

    model_config = SettingsConfigDict(
        env_prefix="POSTGRES_",
        env_file="../infra/.env",
        env_ignore_empty=True,  # "POSTGRES_PORT=" means "use the default"
        extra="ignore",  # the file also holds values for Compose
    )

    user: ClassVar[str]

    host: str = "127.0.0.1"
    port: int = 5432
    db: str = "quest_board"

    # Not a field: it would be read from POSTGRES_PASSWORD, which is the superuser's.
    @property
    @abstractmethod
    def password(self) -> SecretStr: ...

    @property
    def url(self) -> URL:
        # URL.create escapes special characters in the password.
        return URL.create(
            "postgresql+psycopg",
            username=self.user,
            password=self.password.get_secret_value(),
            host=self.host,
            port=self.port,
            database=self.db,
        )


class ApiDatabaseSettings(DatabaseSettings):
    """For the running API: reads and writes rows, cannot change the schema."""

    user = "quest_board_api"
    api_password: SecretStr

    @property
    def password(self) -> SecretStr:
        return self.api_password


class OwnerDatabaseSettings(DatabaseSettings):
    """For migrations only: owns the tables."""

    user = "quest_board_owner"
    owner_password: SecretStr

    @property
    def password(self) -> SecretStr:
        return self.owner_password


class BalanceSettings(BaseSettings):
    """Numbers to adjust while testing, see section 9 of the concept. Each can be
    overridden, for example with BALANCE_HALF_LIFE_DAYS."""

    model_config = SettingsConfigDict(env_prefix="BALANCE_")

    points_s: PositiveInt = 1
    points_m: PositiveInt = 2
    points_l: PositiveInt = 3
    half_life_days: PositiveFloat = 3
    # Neutral points on both sides, so a single quest does not tip the scale.
    prior: PositiveFloat = 2
