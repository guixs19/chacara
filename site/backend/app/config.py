from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    # Tempo de vida do Access Token (curto)
    access_token_expire_minutes: int = 15
    # Tempo de vida do Refresh Token (longo)
    refresh_token_expire_days: int = 7
    database_url: str = "sqlite:///./chacara.db"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()