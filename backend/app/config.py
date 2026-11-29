from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://memreps:memreps@localhost:5432/memreps"
    test_database_url: str = "postgresql+psycopg://memreps:memreps@localhost:5432/memreps_test"
    cors_origins: list[str] = ["http://localhost:5173"]
    session_days: int = 30
    # Random jitter on FSRS intervals so items added together don't all come due together.
    # Tests turn this off for deterministic intervals.
    fsrs_fuzzing: bool = True


settings = Settings()
