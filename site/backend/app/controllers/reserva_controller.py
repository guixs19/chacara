from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Reserva, Visitante
from app.schemas import ReservaInput

VALOR_DIARIA = 600.00
DIAS_BLOQUEIO = 1  # bloqueio de limpeza antes/depois


def _calcular_valor(data_entrada: date, data_saida: date) -> float:
    noites = (data_saida - data_entrada).days
    return noites * VALOR_DIARIA


def _verificar_conflito(db: Session, data_entrada: date, data_saida: date):
    """Verifica se o período (com bloqueio de limpeza) colide com reservas existentes."""
    from datetime import timedelta

    inicio_com_bloqueio = data_entrada - timedelta(days=DIAS_BLOQUEIO)
    fim_com_bloqueio = data_saida + timedelta(days=DIAS_BLOQUEIO)

    conflito = (
        db.query(Reserva)
        .filter(Reserva.status.in_(["pendente", "confirmada"]))
        .filter(Reserva.data_entrada < fim_com_bloqueio)
        .filter(Reserva.data_saida > inicio_com_bloqueio)
        .first()
    )

    if conflito:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Período indisponível. Já existe reserva de "
                f"{conflito.data_entrada} a {conflito.data_saida} "
                f"(inclui bloqueio de limpeza de {DIAS_BLOQUEIO} dia(s))"
            ),
        )


def criar(db: Session, dados: ReservaInput, visitante_id: int):
    # Confirma que o visitante existe
    visitante = db.query(Visitante).filter(Visitante.id == visitante_id).first()
    if not visitante:
        raise HTTPException(status_code=404, detail="Visitante não encontrado")

    _verificar_conflito(db, dados.data_entrada, dados.data_saida)

    valor = _calcular_valor(dados.data_entrada, dados.data_saida)

    reserva = Reserva(
        visitante_id=visitante_id,
        data_entrada=dados.data_entrada,
        data_saida=dados.data_saida,
        num_hospedes=dados.num_hospedes,
        valor_total=valor,
        status="pendente",
        observacoes=dados.observacoes,
    )
    db.add(reserva)
    db.commit()
    db.refresh(reserva)

    return {"mensagem": "Reserva solicitada com sucesso!", "reserva": reserva}


def listar(db: Session, incluir_canceladas: bool = False):
    query = db.query(Reserva)
    if not incluir_canceladas:
        query = query.filter(Reserva.status != "cancelada")
    return query.order_by(Reserva.data_entrada.asc()).all()


def listar_por_visitante(db: Session, visitante_id: int):
    return (
        db.query(Reserva)
        .filter(Reserva.visitante_id == visitante_id)
        .order_by(Reserva.data_entrada.desc())
        .all()
    )


def atualizar_status(db: Session, reserva_id: int, novo_status: str):
    validos = {"pendente", "confirmada", "cancelada", "concluida"}
    if novo_status not in validos:
        raise HTTPException(
            status_code=400,
            detail=f"Status inválido. Use: {', '.join(validos)}",
        )

    reserva = db.query(Reserva).filter(Reserva.id == reserva_id).first()
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva não encontrada")

    reserva.status = novo_status
    db.commit()
    db.refresh(reserva)
    return reserva


def deletar(db: Session, reserva_id: int):
    reserva = db.query(Reserva).filter(Reserva.id == reserva_id).first()
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva não encontrada")
    db.delete(reserva)
    db.commit()