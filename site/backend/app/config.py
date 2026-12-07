import secrets

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # JWT
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15    # access
    refresh_token_expire_days: int = 7       # refresh

    # Banco
    database_url: str = "sqlite:///./chacara.db"

    # Chaves reservadas de ADM
    adm_key_1: str
    adm_key_2: str
    adm_key_3: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()


def validar_chave_adm(chave: str | None) -> bool:
    """
    Retorna True se a chave bater com uma das 3 chaves de ADM.
    Usa compare_digest para evitar timing attack.
    """
    if not chave:
        return False

    chave = chave.strip()
    if not chave:
        return False

    for adm_key in (settings.adm_key_1, settings.adm_key_2, settings.adm_key_3):
        # compare_digest exige str/bytes do mesmo tipo
        if secrets.compare_digest(chave, adm_key):
            return True
    return False