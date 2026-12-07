from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Reserva, Usuario
from app.schemas import ReservaInput

VALOR_DIARIA = 600.0


def listar_usuarios(db: Session):
    return db.query(Usuario).order_by(Usuario.id.asc()).all()


def remover_usuario(db: Session, usuario_id: int, adm_id: int):
    if usuario_id == adm_id:
        raise HTTPException(400, "ADM não pode remover a própria conta")
    u = db.query(Usuario).filter(Usuario.id == usuario_id).first()
    if not u:
        raise HTTPException(404, "Usuário não encontrado")
    # Remove reservas em cascata (ou deixe o FK com ondelete="CASCADE")
    db.query(Reserva).filter(Reserva.usuario_id == usuario_id).delete()
    db.delete(u)
    db.commit()


def listar_reservas(db: Session):
    return db.query(Reserva).order_by(Reserva.data_entrada.desc()).all()


def criar_reserva(db: Session, dados: ReservaInput):
    conflito = (
        db.query(Reserva)
        .filter(
            Reserva.status != "cancelada",
            Reserva.data_entrada < dados.data_saida,
            Reserva.data_saida > dados.data_entrada,
        )
        .first()
    )
    if conflito:
        raise HTTPException(409, "Período indisponível (conflito com outra reserva)")

    noites = max(0, (dados.data_saida - dados.data_entrada).days)
    r = Reserva(
        usuario_id=1,  # ⚠️ ajuste: ADM cria reserva "manual" — veja nota abaixo
        data_entrada=dados.data_entrada,
        data_saida=dados.data_saida,
        num_hospedes=dados.num_hospedes,
        observacoes=dados.observacoes,
        valor_total=noites * VALOR_DIARIA,
        status="confirmada",
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


def remover_reserva(db: Session, reserva_id: int):
    r = db.query(Reserva).filter(Reserva.id == reserva_id).first()
    if not r:
        raise HTTPException(404, "Reserva não encontrada")
    db.delete(r)
    db.commit()