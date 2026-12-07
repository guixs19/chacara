from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.controllers import auth_controller
from app.database import get_db
from app.dependencies import autenticar
from app.schemas import LoginInput, RefreshInput, RegistroInput, TokenOut, UsuarioOut

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/registro", response_model=TokenOut, status_code=201)
def registro(dados: RegistroInput, db: Session = Depends(get_db)):
    return auth_controller.registrar(db, dados)


@router.post("/login", response_model=TokenOut)
def login(dados: LoginInput, db: Session = Depends(get_db)):
    return auth_controller.login(db, dados)


@router.post("/refresh", response_model=TokenOut)
def refresh(dados: RefreshInput, db: Session = Depends(get_db)):
    return auth_controller.renovar(db, dados.refresh_token)


@router.get("/perfil", response_model=UsuarioOut)
def perfil(usuario=Depends(autenticar)):
    return usuario