from datetime import datetime, timedelta, timezone
from typing import Literal
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from app.config import settings

# Instância do Argon2
ph = PasswordHasher()

# ---------------------------------------------------------
# HASH DE SENHA (Argon2)
# ---------------------------------------------------------
def hash_senha(senha: str) -> str:
    return ph.hash(senha)

def verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        ph.verify(senha_hash, senha)
        # Opcional: Se o hash estiver desatualizado, você poderia re-hashear aqui.
        # ph.check_needs_rehash(senha_hash) retorna True se precisar.
        return True
    except VerifyMismatchError:
        return False

# ---------------------------------------------------------
# CRIAÇÃO DE TOKENS
# ---------------------------------------------------------
def criar_access_token(dados: dict) -> str:
    payload = dados.copy()
    payload.update({
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes),
        "type": "access"  # Identificador crucial
    })
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)

def criar_refresh_token(dados: dict) -> str:
    payload = dados.copy()
    payload.update({
        "exp": datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
        "type": "refresh"  # Identificador crucial
    })
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)

# ---------------------------------------------------------
# VERIFICAÇÃO DE TOKEN
# ---------------------------------------------------------
def verificar_token(token: str, tipo_esperado: Literal["access", "refresh"]) -> dict | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        
        # Valida se o token é do tipo que esperamos (access vs refresh)
        if payload.get("type") != tipo_esperado:
            return None
            
        return payload
    except jwt.PyJWTError:
        return None