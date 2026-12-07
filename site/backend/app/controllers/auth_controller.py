from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import admins_do_env
from app.models import Usuario
from app.schemas import LoginInput, RegistroInput, UsuarioOut
from app.security import (
    criar_access_token,
    criar_refresh_token,
    hash_senha,
    verificar_senha,
)


def _montar_token_out(usuario_id: int, nome: str, email: str, role: str) -> dict:
    dados = {"sub": str(usuario_id), "role": role}
    return {
        "usuario": UsuarioOut(id=usuario_id, nome=nome, email=email, role=role),
        "token": criar_access_token(dados),
        "refresh_token": criar_refresh_token(dados),
    }


def _buscar_adm_no_env(email: str, senha: str) -> dict | None:
    """Retorna o ADM do .env se email+senha baterem; senão None."""
    email = (email or "").strip().lower()
    for adm in admins_do_env():
        if adm["email"] == email and verificar_senha(senha, adm["senha_hash"]):
            return adm
    return None


def registrar(db: Session, dados: RegistroInput):
    # Impede que alguém registre com o email de um ADM do .env
    email = dados.email.strip().lower()
    if any(a["email"] == email for a in admins_do_env()):
        raise HTTPException(400, "E-mail reservado")
    if db.query(Usuario).filter(Usuario.email == email).first():
        raise HTTPException(400, "E-mail já cadastrado")

    usuario = Usuario(
        nome=dados.nome,
        email=email,
        senha_hash=hash_senha(dados.senha),
        role="usuario",
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return _montar_token_out(usuario.id, usuario.nome, usuario.email, usuario.role)


def login(db: Session, dados: LoginInput):
    # 1) Tenta ADM no .env
    adm = _buscar_adm_no_env(dados.email, dados.senha)
    if adm:
        # ADM não precisa existir no banco. Usa um "id virtual" negativo
        # para o token/sub não colidir com IDs do banco.
        # Opcional: se você quiser que o ADM também exista no banco, crie aqui.
        return _montar_token_out(
            usuario_id=-1,                 # id virtual (não existe no banco)
            nome=adm["nome"],
            email=adm["email"],
            role="admin",
        )

    # 2) Senão, busca usuário comum no banco
    usuario = db.query(Usuario).filter(Usuario.email == dados.email.strip().lower()).first()
    if not usuario or not verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(401, "Credenciais inválidas")

    return _montar_token_out(usuario.id, usuario.nome, usuario.email, usuario.role)