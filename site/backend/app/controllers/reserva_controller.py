from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Reserva, Usuario, Visitante
from app.schemas import AdminReservaInput, ReservaInput

VALOR_DIARIA = 600.00
DIAS_BLOQUEIO = 1  # bloqueio de limpeza antes/depois

STATUS_ATIVOS = ("pendente", "confirmada")
STATUS_VALIDOS = {"pendente", "confirmada", "cancelada", "concluida"}


# ---------- helpers ----------
def _calcular_valor(data_entrada: date, data_saida: date) -> float:
    noites = (data_saida - data_entrada).days
    return noites * VALOR_DIARIA


def _verificar_conflito(db: Session, data_entrada: date, data_saida: date):
    """
    Considera o bloqueio de limpeza: cada reserva 'ocupa'
    [entrada - DIAS_BLOQUEIO, saida + DIAS_BLOQUEIO).
    """
    inicio = data_entrada - timedelta(days=DIAS_BLOQUEIO)
    fim = data_saida + timedelta(days=DIAS_BLOQUEIO)

    conflito = (
        db.query(Reserva)
        .filter(Reserva.status.in_(STATUS_ATIVOS))
        .filter(Reserva.data_entrada < fim)
        .filter(Reserva.data_saida > inicio)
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


def _validar_futuro(data_entrada: date):
    if data_entrada < date.today():
        raise HTTPException(status_code=400, detail="Data de entrada no passado")


# ---------- criação ----------
def criar_para_usuario(db: Session, usuario_id: int, dados: ReservaInput):
    """Usuário logado cria a própria reserva."""
    _validar_futuro(dados.data_entrada)
    _verificar_conflito(db, dados.data_entrada, dados.data_saida)

    reserva = Reserva(
        usuario_id=usuario_id,             # ← dono obrigatório
        visitante_id=None,                 # opcional
        data_entrada=dados.data_entrada,
        data_saida=dados.data_saida,
        num_hospedes=dados.num_hospedes,
        valor_total=_calcular_valor(dados.data_entrada, dados.data_saida),
        status="pendente",
        observacoes=dados.observacoes,
    )
    db.add(reserva)
    db.commit()
    db.refresh(reserva)
    return {"mensagem": "Reserva solicitada com sucesso!", "reserva": reserva}


def criar_para_admin(db: Session, dados: AdminReservaInput):
    """ADM cria reserva para qualquer usuário (e pode vincular visitante)."""
    usuario = db.query(Usuario).filter(Usuario.id == dados.usuario_id).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    _validar_futuro(dados.data_entrada)
    _verificar_conflito(db, dados.data_entrada, dados.data_saida)

    reserva = Reserva(
        usuario_id=dados.usuario_id,
        visitante_id=None,
        data_entrada=dados.data_entrada,
        data_saida=dados.data_saida,
        num_hospedes=dados.num_hospedes,
        valor_total=_calcular_valor(dados.data_entrada, dados.data_saida),
        status="confirmada",               # ADM já confirma
        observacoes=dados.observacoes,
    )
    db.add(reserva)
    db.commit()
    db.refresh(reserva)
    return reserva


# ---------- leitura ----------
def listar_do_usuario(db: Session, usuario_id: int, incluir_canceladas: bool = True):
    query = db.query(Reserva).filter(Reserva.usuario_id == usuario_id)
    if not incluir_canceladas:
        query = query.filter(Reserva.status != "cancelada")
    return query.order_by(Reserva.data_entrada.desc()).all()


def listar_todas(db: Session, incluir_canceladas: bool = False):
    """Uso exclusivo do ADM."""
    query = db.query(Reserva)
    if not incluir_canceladas:
        query = query.filter(Reserva.status != "cancelada")
    return query.order_by(Reserva.data_entrada.asc()).all()


# ---------- atualização ----------
def atualizar_status(db: Session, reserva_id: int, novo_status: str):
    if novo_status not in STATUS_VALIDOS:
        raise HTTPException(
            status_code=400,
            detail=f"Status inválido. Use: {', '.join(sorted(STATUS_VALIDOS))}",
        )

    reserva = db.query(Reserva).filter(Reserva.id == reserva_id).first()
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva não encontrada")

    reserva.status = novo_status
    db.commit()
    db.refresh(reserva)
    return reserva


def cancelar_do_usuario(db: Session, usuario_id: int, reserva_id: int):
    """Usuário cancela a própria reserva (IDOR-safe)."""
    reserva = (
        db.query(Reserva)
        .filter(Reserva.id == reserva_id, Reserva.usuario_id == usuario_id)
        .first()
    )
    if not reserva:
        # 404 (não 403): não confirma que existe reserva de outro
        raise HTTPException(status_code=404, detail="Reserva não encontrada")

    if reserva.status == "cancelada":
        raise HTTPException(status_code=400, detail="Reserva já cancelada")

    reserva.status = "cancelada"
    db.commit()


# ---------- exclusão (ADM) ----------
def deletar(db: Session, reserva_id: int):
    reserva = db.query(Reserva).filter(Reserva.id == reserva_id).first()
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva não encontrada")
    db.delete(reserva)
    db.commit()