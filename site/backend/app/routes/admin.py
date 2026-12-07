from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.controllers import admin_controller
from app.database import get_db
from app.dependencies import apenas_adm
from app.schemas import ReservaInput, ReservaOut, UsuarioOut

router = APIRouter(prefix="/admin", tags=["ADM"])


# ---------- USUÁRIOS ----------
@router.get("/usuarios", response_model=list[UsuarioOut])
def listar_usuarios(db: Session = Depends(get_db), adm=Depends(apenas_adm)):
    return admin_controller.listar_usuarios(db)


@router.delete("/usuarios/{usuario_id}", status_code=204)
def remover_usuario(usuario_id: int, db: Session = Depends(get_db), adm=Depends(apenas_adm)):
    admin_controller.remover_usuario(db, usuario_id, adm.id)


# ---------- RESERVAS ----------
@router.get("/reservas", response_model=list[ReservaOut])
def listar_reservas(db: Session = Depends(get_db), adm=Depends(apenas_adm)):
    return admin_controller.listar_reservas(db)


@router.post("/reservas", response_model=ReservaOut, status_code=201)
def criar_reserva(dados: ReservaInput, db: Session = Depends(get_db), adm=Depends(apenas_adm)):
    return admin_controller.criar_reserva(db, dados)


@router.delete("/reservas/{reserva_id}", status_code=204)
def remover_reserva(reserva_id: int, db: Session = Depends(get_db), adm=Depends(apenas_adm)):
    admin_controller.remover_reserva(db, reserva_id)