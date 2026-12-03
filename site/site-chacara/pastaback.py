"""
Monta toda a estrutura do backend Python (FastAPI) da Chácara Pandora.
Uso:  python montar_backend.py
"""

from pathlib import Path

BASE = Path("backend")

# =========================================================
# CONTEÚDO DOS ARQUIVOS
# =========================================================
ARQUIVOS = {

# -------------------- requirements.txt --------------------
"requirements.txt": """fastapi==0.115.6
uvicorn[standard]==0.34.0
sqlalchemy==2.0.36
pydantic==2.10.4
pydantic-settings==2.7.0
email-validator==2.2.0
pyjwt==2.10.1
passlib[bcrypt]==1.7.4
bcrypt==4.2.1
python-multipart==0.0.20
""",

# -------------------- .env.example --------------------
".env.example": """# Copie este arquivo para .env e preencha JWT_SECRET
JWT_SECRET=troque_por_uma_string_muito_longa_aleatoria
JWT_EXPIRES_MINUTES=10080
DATABASE_URL=sqlite:///./chacara.db
""",

# -------------------- .env --------------------
".env": """JWT_SECRET=COLE_AQUI_O_RESULTADO_DO_COMANDO_SECRETS
JWT_EXPIRES_MINUTES=10080
DATABASE_URL=sqlite:///./chacara.db
""",

# -------------------- .gitignore --------------------
".gitignore": """__pycache__/
*.py[cod]
*.db
.env
.venv/
venv/
.pytest_cache/
""",

# -------------------- app/__init__.py --------------------
"app/__init__.py": """# Torna a pasta "app" um pacote Python
""",

# -------------------- app/config.py --------------------
"app/config.py": """from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    jwt_secret: str
    jwt_expires_minutes: int = 60 * 24 * 7  # 7 dias
    database_url: str = "sqlite:///./chacara.db"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
""",

# -------------------- app/database.py --------------------
"app/database.py": """from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings


engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
""",

# -------------------- app/models.py --------------------
"app/models.py": """from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.sql import func

from app.database import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="usuario", nullable=False)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())


class Visitante(Base):
    __tablename__ = "visitantes"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    telefone = Column(String(20), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    origem = Column(String(50), default="site", nullable=False)
    status = Column(String(20), default="novo", nullable=False)
    observacoes = Column(String(500), nullable=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())
""",

# -------------------- app/schemas.py --------------------
"app/schemas.py": """import re

from pydantic import BaseModel, EmailStr, Field, field_validator


# =====================================================
# AUTH
# =====================================================
class RegistroInput(BaseModel):
    nome: str = Field(min_length=3, max_length=100)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=100)


class LoginInput(BaseModel):
    email: EmailStr
    senha: str


class UsuarioOut(BaseModel):
    id: int
    nome: str
    email: EmailStr
    role: str

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    usuario: UsuarioOut
    token: str


# =====================================================
# VISITANTE
# =====================================================
class VisitanteInput(BaseModel):
    nome: str = Field(min_length=3, max_length=100)
    telefone: str
    email: EmailStr

    @field_validator("nome")
    @classmethod
    def apenas_letras(cls, v: str) -> str:
        if not re.fullmatch(r"[A-Za-z\\u00C0-\\u00FF\\s]+", v):
            raise ValueError("Nome deve conter apenas letras")
        return v.strip()

    @field_validator("telefone")
    @classmethod
    def limpar_telefone(cls, v: str) -> str:
        so_digitos = re.sub(r"\\D", "", v)
        if len(so_digitos) not in (10, 11):
            raise ValueError("Telefone deve ter 10 ou 11 dígitos")
        return so_digitos


class VisitanteOut(BaseModel):
    id: int
    nome: str
    telefone: str
    email: EmailStr
    origem: str
    status: str
    observacoes: str | None = None

    model_config = {"from_attributes": True}


class VisitanteResposta(BaseModel):
    mensagem: str
    novo: bool
    visitante: VisitanteOut
""",

# -------------------- app/security.py --------------------
"app/security.py": """from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.config import settings


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_senha(senha: str) -> str:
    return pwd_context.hash(senha)


def verificar_senha(senha: str, senha_hash: str) -> bool:
    return pwd_context.verify(senha, senha_hash)


def gerar_token(dados: dict) -> str:
    payload = dados.copy()
    payload["exp"] = datetime.now(timezone.utc) + timedelta(
        minutes=settings.jwt_expires_minutes
    )
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def verificar_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
""",

# -------------------- app/dependencies.py --------------------
"app/dependencies.py": """from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Usuario
from app.security import verificar_token


bearer_scheme = HTTPBearer(auto_error=False)


def autenticar(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    if creds is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token não fornecido",
        )

    payload = verificar_token(creds.credentials)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado",
        )

    usuario = db.query(Usuario).filter(Usuario.id == payload.get("id")).first()
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário não encontrado",
        )

    return usuario


def autorizar(*roles_permitidos: str):
    def verificar(usuario: Usuario = Depends(autenticar)) -> Usuario:
        if usuario.role not in roles_permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Acesso negado",
            )
        return usuario

    return verificar
""",

# -------------------- app/controllers/__init__.py --------------------
"app/controllers/__init__.py": """# Pacote controllers
""",

# -------------------- app/controllers/auth_controller.py --------------------
"app/controllers/auth_controller.py": """from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Usuario
from app.schemas import LoginInput, RegistroInput
from app.security import gerar_token, hash_senha, verificar_senha


def registrar(db: Session, dados: RegistroInput):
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

    token = gerar_token(
        {"id": usuario.id, "email": usuario.email, "role": usuario.role}
    )
    return {"usuario": usuario, "token": token}


def login(db: Session, dados: LoginInput):
    usuario = db.query(Usuario).filter(Usuario.email == dados.email).first()

    if not usuario or not verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(status_code=401, detail="Credenciais inválidas")

    token = gerar_token(
        {"id": usuario.id, "email": usuario.email, "role": usuario.role}
    )
    return {"usuario": usuario, "token": token}
""",

# -------------------- app/controllers/visitante_controller.py --------------------
"app/controllers/visitante_controller.py": """from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Visitante
from app.schemas import VisitanteInput


def cadastrar(db: Session, dados: VisitanteInput):
    existente = db.query(Visitante).filter(Visitante.email == dados.email).first()

    if existente:
        existente.nome = dados.nome
        existente.telefone = dados.telefone
        db.commit()
        db.refresh(existente)
        return {
            "mensagem": "Bem-vindo de volta!",
            "novo": False,
            "visitante": existente,
        }

    novo = Visitante(
        nome=dados.nome,
        telefone=dados.telefone,
        email=dados.email,
    )
    db.add(novo)
    db.commit()
    db.refresh(novo)
    return {
        "mensagem": "Cadastro realizado com sucesso!",
        "novo": True,
        "visitante": novo,
    }


def listar(db: Session):
    return db.query(Visitante).order_by(Visitante.criado_em.desc()).all()


def buscar_por_id(db: Session, visitante_id: int) -> Visitante:
    v = db.query(Visitante).filter(Visitante.id == visitante_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Visitante não encontrado")
    return v


def atualizar_status(db: Session, visitante_id: int, novo_status: str) -> Visitante:
    status_validos = {"novo", "contatado", "convertido", "descartado"}
    if novo_status not in status_validos:
        raise HTTPException(
            status_code=400,
            detail=f"Status inválido. Use um de: {', '.join(status_validos)}",
        )
    v = buscar_por_id(db, visitante_id)
    v.status = novo_status
    db.commit()
    db.refresh(v)
    return v


def deletar(db: Session, visitante_id: int) -> None:
    v = buscar_por_id(db, visitante_id)
    db.delete(v)
    db.commit()
""",

# -------------------- app/routes/__init__.py --------------------
"app/routes/__init__.py": """# Pacote routes
""",

# -------------------- app/routes/auth.py --------------------
"app/routes/auth.py": """from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.controllers import auth_controller
from app.database import get_db
from app.dependencies import autenticar
from app.schemas import LoginInput, RegistroInput, TokenOut, UsuarioOut


router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/registro", response_model=TokenOut, status_code=201)
def registro(dados: RegistroInput, db: Session = Depends(get_db)):
    return auth_controller.registrar(db, dados)


@router.post("/login", response_model=TokenOut)
def login(dados: LoginInput, db: Session = Depends(get_db)):
    return auth_controller.login(db, dados)


@router.get("/perfil", response_model=UsuarioOut)
def perfil(usuario=Depends(autenticar)):
    return usuario
""",

# -------------------- app/routes/visitantes.py --------------------
"app/routes/visitantes.py": """from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.controllers import visitante_controller
from app.database import get_db
from app.dependencies import autenticar, autorizar
from app.schemas import VisitanteInput, VisitanteOut, VisitanteResposta


router = APIRouter(prefix="/visitantes", tags=["Visitantes"])


@router.post("/", response_model=VisitanteResposta, status_code=201)
def cadastrar(dados: VisitanteInput, db: Session = Depends(get_db)):
    return visitante_controller.cadastrar(db, dados)


@router.get("/", response_model=list[VisitanteOut])
def listar(db: Session = Depends(get_db), _=Depends(autenticar)):
    return visitante_controller.listar(db)


@router.get("/{visitante_id}", response_model=VisitanteOut)
def buscar(visitante_id: int, db: Session = Depends(get_db), _=Depends(autenticar)):
    return visitante_controller.buscar_por_id(db, visitante_id)


@router.patch("/{visitante_id}/status", response_model=VisitanteOut)
def atualizar_status(
    visitante_id: int,
    novo_status: str,
    db: Session = Depends(get_db),
    _=Depends(autorizar("admin")),
):
    return visitante_controller.atualizar_status(db, visitante_id, novo_status)


@router.delete("/{visitante_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar(
    visitante_id: int,
    db: Session = Depends(get_db),
    _=Depends(autorizar("admin")),
):
    visitante_controller.deletar(db, visitante_id)
    return None
""",

# -------------------- app/main.py --------------------
"app/main.py": """from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routes import auth, visitantes


Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="API Chácara Pandora",
    version="1.0.0",
    description="Back-end do sistema da Chácara Pandora",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(visitantes.router, prefix="/api")


@app.get("/api/health", tags=["Health"])
def health():
    return {"ok": True}
""",
}


# =========================================================
# EXECUÇÃO
# =========================================================
def main():
    print("=" * 50)
    print("   MONTANDO BACKEND PYTHON - CHÁCARA PANDORA")
    print("=" * 50)

    # Cria pasta base
    BASE.mkdir(exist_ok=True)
    print(f"[OK] Pasta base: {BASE}/")

    for caminho_str, conteudo in ARQUIVOS.items():
        caminho = BASE / caminho_str
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(conteudo, encoding="utf-8")
        print(f"[OK] {caminho}")

    print()
    print("=" * 50)
    print("   ✅ BACKEND MONTADO COM SUCESSO!")
    print("=" * 50)
    print()
    print("Próximos passos:")
    print("  1. cd backend")
    print("  2. py -m pip install -r requirements.txt")
    print("  3. py -c \"import secrets; print(secrets.token_hex(64))\"")
    print("     ^ cole o resultado no .env (JWT_SECRET)")
    print("  4. py -m uvicorn app.main:app --reload --port 3000")
    print("  5. abra http://localhost:3000/docs")


if __name__ == "__main__":
    main()