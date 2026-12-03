from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models import Usuario
from app.schemas import LoginInput, RegistroInput
from app.security import (
    verificar_senha, hash_senha,
    criar_access_token, criar_refresh_token, verificar_token
)

def registrar(db: Session, dados: RegistroInput):
    # ... (mesma lógica de antes, mas usando hash_senha do argon2) ...
    if db.query(Usuario).filter(Usuario.email == dados.email).first():
        raise HTTPException(status_code=409, detail="E-mail já cadastrado")
    usuario = Usuario(
        nome=dados.nome,
        email=dados.email,
        senha_hash=hash_senha(dados.senha),
        role="usuario",
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    
    # Gera os dois tokens
    tokens = _gerar_tokens(usuario)
    return {"usuario": usuario, **tokens}

def login(db: Session, dados: LoginInput):
    usuario = db.query(Usuario).filter(Usuario.email == dados.email).first()
    if not usuario or not verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    
    tokens = _gerar_tokens(usuario)
    return {"usuario": usuario, **tokens}

def refresh_token(db: Session, refresh_token_str: str):
    # 1. Verifica se o token é válido e é do tipo 'refresh'
    payload = verificar_token(refresh_token_str, tipo_esperado="refresh")
    if not payload:
        raise HTTPException(status_code=401, detail="Refresh token inválido ou expirado")
    
    # 2. Busca o usuário
    usuario = db.query(Usuario).filter(Usuario.id == payload.get("id")).first()
    if not usuario:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")

    # 3. Gera um NOVO par de tokens (Rotação)
    # Aqui você poderia implementar uma blacklist para invalidar o refresh antigo,
    # mas para começar, gerar novos tokens já é um bom avanço.
    novos_tokens = _gerar_tokens(usuario)
    return novos_tokens

def _gerar_tokens(usuario: Usuario) -> dict:
    """Helper para gerar o par de tokens para um usuário."""
    dados_base = {"id": usuario.id, "email": usuario.email, "role": usuario.role}
    return {
        "access_token": criar_access_token(dados_base),
        "refresh_token": criar_refresh_token(dados_base),
        "token_type": "bearer"
    }