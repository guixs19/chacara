from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    database_url: str = "sqlite:///./chacara.db"

    # ADM 1
    adm1_nome: str
    adm1_email: str
    adm1_senha_hash: str

    # ADM 2
    adm2_nome: str
    adm2_email: str
    adm2_senha_hash: str

    # ADM 3
    adm3_nome: str
    adm3_email: str
    adm3_senha_hash: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()


def admins_do_env() -> list[dict]:
    """Lista dos 3 ADMs definidos no .env."""
    return [
        {
            "nome": settings.adm1_nome.strip(),
            "email": settings.adm1_email.strip().lower(),
            "senha_hash": settings.adm1_senha_hash,
        },
        {
            "nome": settings.adm2_nome.strip(),
            "email": settings.adm2_email.strip().lower(),
            "senha_hash": settings.adm2_senha_hash,
        },
        {
            "nome": settings.adm3_nome.strip(),
            "email": settings.adm3_email.strip().lower(),
            "senha_hash": settings.adm3_senha_hash,
        },
    ]