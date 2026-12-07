from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Visitante
from app.schemas import VisitanteInput

STATUS_VALIDOS = {"novo", "contatado", "convertido", "descartado"}

# Campos que o cliente PODE atualizar via atualizar_dados
CAMPOS_ATUALIZAVEIS = {"nome", "telefone", "email", "origem", "observacoes"}


def _normalizar_email(email: str) -> str:
    return email.strip().lower()


def cadastrar(db: Session, dados: VisitanteInput):
    email_norm = _normalizar_email(dados.email)

    existente = (
        db.query(Visitante)
        .filter(func.lower(Visitante.email) == email_norm)
        .first()
    )
    if existente:
        return {
            "mensagem": "Visitante já cadastrado",
            "novo": False,
            "visitante": existente,
        }

    visitante = Visitante(
        nome=dados.nome.strip(),
        telefone=dados.telefone,
        email=email_norm,
        origem="site",
        status="novo",
    )
    db.add(visitante)
    db.commit()
    db.refresh(visitante)
    return {
        "mensagem": "Cadastro realizado com sucesso!",
        "novo": True,
        "visitante": visitante,
    }


def listar(db: Session, status: str | None = None, limite: int = 100):
    if status and status not in STATUS_VALIDOS:
        raise HTTPException(
            status_code=400,
            detail=f"Status inválido. Use: {', '.join(sorted(STATUS_VALIDOS))}",
        )

    query = db.query(Visitante)
    if status:
        query = query.filter(Visitante.status == status)

    return (
        query.order_by(Visitante.criado_em.desc())
        .limit(min(limite, 500))  # teto defensivo
        .all()
    )


def estatisticas(db: Session):
    total = db.query(Visitante).count()

    # Agregação no banco (não carrega todos em memória)
    linhas = (
        db.query(Visitante.status, func.count(Visitante.id))
        .group_by(Visitante.status)
        .all()
    )
    por_status = {status: qtd for status, qtd in linhas}

    return {"total": total, "por_status": por_status}


def buscar_por_id(db: Session, visitante_id: int):
    v = db.query(Visitante).filter(Visitante.id == visitante_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Visitante não encontrado")
    return v


def atualizar_dados(db: Session, visitante_id: int, dados: dict):
    v = buscar_por_id(db, visitante_id)

    # Whitelist: só campos permitidos
    for campo, valor in dados.items():
        if campo not in CAMPOS_ATUALIZAVEIS:
            continue
        if campo == "email" and valor:
            valor = _normalizar_email(valor)
        if isinstance(valor, str):
            valor = valor.strip()
        setattr(v, campo, valor)

    db.commit()
    db.refresh(v)
    return v


def atualizar_status(db: Session, visitante_id: int, novo_status: str):
    if novo_status not in STATUS_VALIDOS:
        raise HTTPException(
            status_code=400,
            detail=f"Status inválido. Use: {', '.join(sorted(STATUS_VALIDOS))}",
        )

    v = buscar_por_id(db, visitante_id)
    v.status = novo_status
    db.commit()
    db.refresh(v)
    return v


def deletar(db: Session, visitante_id: int):
    v = buscar_por_id(db, visitante_id)
    db.delete(v)
    db.commit()
    return {"mensagem": "Visitante removido", "id": visitante_id}