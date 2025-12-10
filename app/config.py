from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Loaded from environment / .env via pydantic-settings (no hard-coded URI)
    MONGO_URI: str
    MONGO_DB_NAME: str

    GOOGLE_CREDENTIALS_FILE: str | None = None  # path to service account json
    GOOGLE_CALENDAR_ID: str | None = None       # primary calendar id or custom
    EMAIL_FROM: str | None = None               # from address
    EMAIL_TO: str | None = None                 # default recipient

    TIMEZONE: str = "Asia/Kolkata"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
