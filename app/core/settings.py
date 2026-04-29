from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    POSTGRES_DB: str

    EMAIL_USERNAME: str
    EMAIL_PASSWORD: str
    EMAIL_SERVER: str = "smtp.gmail.com"
    EMAIL_PORT: int = 587
    EMAIL_FROM: str

    APP_BASE_URL: str = "http://localhost:8000"
    APP_FRONTEND_URL: str = "http://localhost:3000"
    API_PREFIX: str = "/api/v1"

    AUTO_CREATE_TABLES: bool = True
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    SECRET_KEY: str

    GOOGLE_CLIENT_ID: str | None = None
    GOOGLE_CLIENT_SECRET: str | None = None
    MICROSOFT_CLIENT_ID: str | None = None
    MICROSOFT_CLIENT_SECRET: str | None = None
    MICROSOFT_TENANT_ID: str = "common"

    REDIS_URL: str | None = None
    RATE_LIMIT_BACKEND: str = "memory"

    LOG_FORMAT: str = "text"
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
