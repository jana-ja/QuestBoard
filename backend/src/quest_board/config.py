from abc import abstractmethod
from itertools import pairwise
from typing import ClassVar, Self

from pydantic import (
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
    SecretStr,
    model_validator,
)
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


class AuthSettings(BaseSettings):
    """Signing in, see ADR-0004. Each can be overridden, for example with
    AUTH_SESSION_DAYS."""

    model_config = SettingsConfigDict(env_prefix="AUTH_", env_ignore_empty=True)

    # The addresses of the frontend, as the browser sends them in "Origin". On the
    # server compose.prod.yaml sets the real one, these are for local development:
    # Caddy, Vite, and the API documentation. In the environment a JSON list.
    allowed_origins: frozenset[str] = frozenset(
        f"http://{host}:{port}"
        for host in ("localhost", "127.0.0.1")
        for port in (8080, 5173, 8000)
    )

    # Starts again when the session is used.
    session_days: PositiveInt = 30

    # Failed logins within the window. More per IP: a household shares one address.
    attempts_per_name: PositiveInt = 10
    attempts_per_ip: PositiveInt = 30
    attempts_window_minutes: PositiveInt = 15


class BalanceSettings(BaseSettings):
    """Numbers to adjust while testing, see section 9 of the concept. Each can be
    overridden, for example with BALANCE_HALF_LIFE_DAYS. New ones also belong in
    infra/compose.yaml."""

    model_config = SettingsConfigDict(env_prefix="BALANCE_", env_ignore_empty=True)

    points_s: PositiveInt = 1
    points_m: PositiveInt = 2
    points_l: PositiveInt = 3
    half_life_days: PositiveFloat = 3
    # Neutral points on both sides, so a single quest of size M does not tip the scales.
    prior: PositiveFloat = 4
    # The share of fun to aim for, and how far from it still counts as balanced.
    target: float = Field(default=0.5, gt=0, lt=1)
    zone: float = Field(default=0.1, gt=0, lt=0.5)
    # With so many points on its side a pan is full, about half of a normal week. Below
    # the other number, on both sides together, the scales count as empty.
    full_points: PositiveFloat = 10
    empty_points: PositiveFloat = 0.5


class GuildSettings(BaseSettings):
    """From how many points on a guild gives a rank, see section 10 of the concept. The
    first rank comes with the first point. Each can be overridden, for example with
    GUILD_MASTER. New ones also belong in infra/compose.yaml."""

    model_config = SettingsConfigDict(env_prefix="GUILD_", env_ignore_empty=True)

    apprentice: PositiveInt = 10
    journeyman: PositiveInt = 30
    master: PositiveInt = 80
    council: PositiveInt = 200
    legend: PositiveInt = 500

    @model_validator(mode="after")
    def _check_order(self) -> Self:
        steps = (
            1,
            self.apprentice,
            self.journeyman,
            self.master,
            self.council,
            self.legend,
        )
        if any(lower >= higher for lower, higher in pairwise(steps)):
            raise ValueError("every rank needs more points than the one before")
        return self


class PoolSettings(BaseSettings):
    """How quests are drawn from the pool, see section 7 of the concept. Each can be
    overridden, for example with POOL_SLOTS. New ones also belong in
    infra/compose.yaml."""

    model_config = SettingsConfigDict(env_prefix="POOL_", env_ignore_empty=True)

    # Both sides always have 2, the others follow the balance.
    slots: int = Field(default=6, ge=4)
    # How much the balance moves the slots. With 6 of them, 2.5 moves one exactly when
    # the scales leave the balanced zone (0.1).
    balance_effect: NonNegativeFloat = 2.5
    # How much open work on the fixed side moves them towards fun. With 6 slots, 0.4
    # moves one from 4 quests on.
    fixed_work_effect: NonNegativeFloat = 0.4
    # Each time a work quest was passed over adds this to its weight of 1.
    weight_per_offer: NonNegativeFloat = 0.25
    max_weight: float = Field(default=3, ge=1)
    # A quest that turns into a main quest gets more weight during these days before,
    # up to this much, and is certain to appear in the last ones.
    escalation_days: PositiveInt = 30
    escalation_weight: NonNegativeFloat = 5
    guaranteed_days: NonNegativeInt = 3
    # Rest and exploration take turns, looking back this far.
    variety_days: PositiveInt = 14
