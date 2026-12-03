from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.controllers import reserva_controller
from app.database import get_db
from app.dependencies import autenticar
from app.schemas import ReservaInput, ReservaOut, ReservaResposta


router = APIRouter(prefix="/reservas", tags=["Reservas"])


@router.get("/", response_model=list[ReservaOut])
def listar(
    incluir_canceladas: bool = False,
    db: Session = Depends(get_db),
):
    """
    Lista reservas para o calendário público.
    Público — o front precisa disso pra desenhar o calendário.
    """
    return reserva_controller.listar(db, incluir_canceladas=incluir_canceladas)


@router.post("/", response_model=ReservaResposta, status_code=201)
def criar(
    dados: ReservaInput,
    visitante_id: int,
    db: Session = Depends(get_db),
):
    """Cria uma reserva para o visitante informado."""
    return reserva_controller.criar(db, dados, visitante_id)


@router.get("/{reserva_id}", response_model=ReservaOut)
def buscar(reserva_id: int, db: Session = Depends(get_db)):
    r = db.query(__import__("app.models", fromlist=["Reserva"]).Reserva).filter_by(id=reserva_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Reserva não encontrada")
    return r


@router.patch("/{reserva_id}/status", response_model=ReservaOut)
def atualizar_status(
    reserva_id: int,
    novo_status: str,
    db: Session = Depends(get_db),
    _=Depends(autenticar),
):
    """Confirma/cancela/conclui reserva — só usuários logados."""
    return reserva_controller.atualizar_status(db, reserva_id, novo_status)


@router.delete("/{reserva_id}", status_code=204)
def deletar(
    reserva_id: int,
    db: Session = Depends(get_db),
    _=Depends(autenticar),
):
    reserva_controller.deletar(db, reserva_id)
    return None