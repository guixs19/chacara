from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Usuario
from app.security import verificar_token

bearer = HTTPBearer()


def autenticar(
    cred: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
):
    """Valida o access token e devolve o usuário do banco."""
    payload = verificar_token(cred.credentials, tipo_esperado="access")
    if not payload:
        raise HTTPException(401, "Token inválido ou expirado")

    try:
        usuario_id = int(payload["sub"])
    except (KeyError, ValueError):
        raise HTTPException(401, "Token inválido")

    usuario = db.query(Usuario).get(usuario_id)
    if not usuario:
        raise HTTPException(401, "Usuário não encontrado")
    return usuario


def autorizar(*roles: str):
    """
    Dependência genérica: exige que usuario.role esteja em `roles`.
    Uso:
        Depends(autorizar("admin"))
        Depends(autorizar("admin", "moderador"))
    """
    def _check(usuario=Depends(autenticar)):
        if usuario.role not in roles:
            raise HTTPException(403, "Acesso negado")
        return usuario
    return _check


def apenas_adm(usuario=Depends(autenticar)):
    """Atalho para autorizar('admin')."""
    if usuario.role != "admin":
        raise HTTPException(403, "Acesso restrito a ADM")
    return usuario