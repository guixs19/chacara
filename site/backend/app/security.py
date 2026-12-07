from datetime import datetime, timedelta, timezone
from typing import Literal
import html
import re

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.config import settings

# Instância do Argon2
ph = PasswordHasher()

# =========================================================
# HASH DE SENHA (Argon2)
# =========================================================
def hash_senha(senha: str) -> str:
    return ph.hash(senha)


def verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        ph.verify(senha_hash, senha)
        # Se o hash estiver desatualizado, re-hashearia aqui:
        # if ph.check_needs_rehash(senha_hash):
        #     ...
        return True
    except VerifyMismatchError:
        return False


# =========================================================
# CRIAÇÃO DE TOKENS
# =========================================================
def criar_access_token(dados: dict) -> str:
    payload = dados.copy()
    payload.update({
        "exp": datetime.now(timezone.utc) + timedelta(
            minutes=settings.access_token_expire_minutes
        ),
        "type": "access",
    })
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def criar_refresh_token(dados: dict) -> str:
    payload = dados.copy()
    payload.update({
        "exp": datetime.now(timezone.utc) + timedelta(
            days=settings.refresh_token_expire_days
        ),
        "type": "refresh",
    })
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


# =========================================================
# VERIFICAÇÃO DE TOKEN
# =========================================================
def verificar_token(token: str, tipo_esperado: Literal["access", "refresh"]) -> dict | None:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        if payload.get("type") != tipo_esperado:
            return None
        return payload
    except jwt.PyJWTError:
        return None


# =========================================================
# SANITIZAÇÃO ANTI-XSS (defesa em profundidade)
# =========================================================
# Padrões de conteúdo perigoso em strings livres.
# Não substitui a defesa no front (textContent), mas remove
# a maior parte dos payloads XSS antes de gravar no banco.
_TAG_RE = re.compile(r"<\s*/?\s*[a-zA-Z][^>]*>")          # <tag>, </tag>, <tag attr>
_SCRIPT_RE = re.compile(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", re.I | re.S)
_EVENT_RE = re.compile(r"\son\w+\s*=", re.I)              # onclick=, onerror=
_JS_URI_RE = re.compile(r"(javascript|data|vbscript)\s*:", re.I)
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")  # controles


def sanitizar_texto(valor: str | None, *, max_len: int | None = None) -> str | None:
    """
    Remove vetores comuns de XSS de uma string livre e devolve texto puro.

    - Remove tags HTML (`<script>`, `<img onerror=...>`, etc.)
    - Remove `javascript:`, `data:`, `vbscript:` em URIs
    - Remove atributos de evento (`onerror=`, `onclick=`)
    - Remove caracteres de controle
    - Faz escape de `& < > " '` (defesa extra caso o front use innerHTML por engano)
    - Aplica `strip()` e, opcionalmente, trunca em `max_len`

    Uso típico: campos livres como `nome`, `observacoes`.
    NÃO use em campos que precisam de HTML (não é o caso deste projeto).
    """
    if valor is None:
        return None

    s = str(valor)

    # 1) remove blocos <script>...</script> primeiro (greedy controlado)
    s = _SCRIPT_RE.sub("", s)
    # 2) remove qualquer tag HTML restante
    s = _TAG_RE.sub("", s)
    # 3) remove atributos de evento soltos (ex.: " onerror=alert(1)")
    s = _EVENT_RE.sub(" ", s)
    # 4) remove URIs perigosas (javascript:, data:, vbscript:)
    s = _JS_URI_RE.sub("", s)
    # 5) remove caracteres de controle
    s = _CTRL_RE.sub("", s)
    # 6) normaliza espaços
    s = s.strip()

    if max_len is not None and len(s) > max_len:
        s = s[:max_len]

    # 7) escape de entidades HTML (defesa em profundidade).
    #    Se o front usar textContent, isso é inofensivo.
    #    Se alguém usar innerHTML por engano, evita execução.
    s = html.escape(s, quote=True)

    return s


def sanitizar_email(valor: str | None) -> str | None:
    """Email: lower + strip + remove controle. EmailStr já valida o formato."""
    if valor is None:
        return None
    s = str(valor).strip().lower()
    s = _CTRL_RE.sub("", s)
    return s


def sanitizar_telefone(valor: str | None) -> str | None:
    """Telefone: só dígitos (o schema já valida 10/11)."""
    if valor is None:
        return None
    return re.sub(r"\D", "", str(valor))


def contem_payload_xss(valor: str | None) -> bool:
    """
    Heurística: True se a string parece conter payload XSS.
    Útil para rejeitar (400) em vez de sanitizar silenciosamente.
    """
    if not valor:
        return False
    s = str(valor)
    return bool(
        _SCRIPT_RE.search(s)
        or _TAG_RE.search(s)
        or _EVENT_RE.search(s)
        or _JS_URI_RE.search(s)
    )