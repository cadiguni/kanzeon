from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://radar:radar@localhost:5432/radar"
    collect_interval_minutes: int = 30


settings = Settings()
