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


def apenas_adm(usuario=Depends(autenticar)):
    if usuario.role != "adm":
        raise HTTPException(403, "Acesso restrito a ADM")
    return usuario