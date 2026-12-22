from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class DatabaseSettings(BaseSettings):
    """Connection to PostgreSQL, read from POSTGRES_HOST, POSTGRES_PASSWORD etc.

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

    host: str = "127.0.0.1"
    port: int = 5432
    user: str = "postgres"
    password: SecretStr
    db: str = "quest_board"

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
