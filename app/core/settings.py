from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ==============================
    # 🐘 DATABASE
    # ==============================
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    POSTGRES_DB: str

    # ==============================
    # 📧 EMAIL
    # ==============================
    EMAIL_USERNAME: str
    EMAIL_PASSWORD: str
    EMAIL_SERVER: str = "smtp.gmail.com"
    EMAIL_PORT: int = 587
    EMAIL_FROM: str

    # ==============================
    # 🌐 APP
    # ==============================
    APP_BASE_URL: str = "http://localhost:8000"
    APP_FRONTEND_URL: str = "http://localhost:3000"
    API_PREFIX: str = "/api/v1"

    # ==============================
    # ⚙️ CONFIG
    # ==============================
    AUTO_CREATE_TABLES: bool = False
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ==============================
    # 🔐 SECURITY (JWT)
    # ==============================
    SECRET_KEY: str  # 🔥 OBLIGATORIO

    # ==============================
    # ⚙️ CONFIG Pydantic
    # ==============================
    GOOGLE_CLIENT_ID: str | None = None
    GOOGLE_CLIENT_SECRET: str | None = None
    MICROSOFT_CLIENT_ID: str | None = None
    MICROSOFT_CLIENT_SECRET: str | None = None
    MICROSOFT_TENANT_ID: str = "common"

    # Proxies propios delante de la API (0 = ignorar X-Forwarded-For)
    TRUSTED_PROXY_COUNT: int = 0

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

    # ==============================
    # 🔗 DATABASE URL
    # ==============================
    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


# ==============================
# 🚀 INSTANCIA GLOBAL
# ==============================
settings = Settings()
