from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import validar_chave_adm
from app.models import Usuario
from app.schemas import LoginInput, RegistroInput, UsuarioOut
from app.security import (
    criar_access_token,
    criar_refresh_token,
    hash_senha,
    verificar_senha,
)


def _montar_token_out(usuario: Usuario) -> dict:
    dados_token = {"sub": str(usuario.id), "role": usuario.role}
    return {
        "usuario": UsuarioOut.model_validate(usuario),
        "token": criar_access_token(dados_token),
    }


def registrar(db: Session, dados: RegistroInput):
    if db.query(Usuario).filter(Usuario.email == dados.email).first():
        raise HTTPException(400, "E-mail já cadastrado")

    usuario = Usuario(
        nome=dados.nome,
        email=dados.email,
        senha_hash=hash_senha(dados.senha),
        role="user",
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    return _montar_token_out(usuario)


def login(db: Session, dados: LoginInput):
    usuario = db.query(Usuario).filter(Usuario.email == dados.email).first()
    if not usuario or not verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(401, "Credenciais inválidas")

    if dados.chave_adm:
        if not validar_chave_adm(dados.chave_adm):
            raise HTTPException(403, "Chave de ADM inválida")
        if usuario.role != "adm":
            usuario.role = "adm"
            db.commit()
            db.refresh(usuario)

    return _montar_token_out(usuario)