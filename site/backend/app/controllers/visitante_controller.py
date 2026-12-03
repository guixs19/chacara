from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Visitante
from app.schemas import VisitanteInput


def cadastrar(db: Session, dados: VisitanteInput):
    existente = db.query(Visitante).filter(Visitante.email == dados.email).first()
    if existente:
        return {"mensagem": "Visitante já cadastrado", "novo": False, "visitante": existente}
    visitante = Visitante(nome=dados.nome, telefone=dados.telefone, email=dados.email, origem="site", status="novo")
    db.add(visitante); db.commit(); db.refresh(visitante)
    return {"mensagem": "Cadastro realizado com sucesso!", "novo": True, "visitante": visitante}


def listar(db: Session, status: str | None = None, limite: int = 100):
    query = db.query(Visitante)
    if status:
        query = query.filter(Visitante.status == status)
    return query.order_by(Visitante.criado_em.desc()).limit(limite).all()


def estatisticas(db: Session):
    total = db.query(Visitante).count()
    por_status = {}
    for v in db.query(Visitante).all():
        por_status[v.status] = por_status.get(v.status, 0) + 1
    return {"total": total, "por_status": por_status}


def buscar_por_id(db: Session, visitante_id: int):
    v = db.query(Visitante).filter(Visitante.id == visitante_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Visitante nao encontrado")
    return v


def atualizar_dados(db: Session, visitante_id: int, dados: dict):
    v = buscar_por_id(db, visitante_id)
    for campo, valor in dados.items():
        if hasattr(v, campo) and campo not in ("id", "criado_em"):
            setattr(v, campo, valor)
    db.commit(); db.refresh(v); return v


def atualizar_status(db: Session, visitante_id: int, novo_status: str):
    validos = {"novo", "contatado", "convertido", "descartado"}
    if novo_status not in validos:
        raise HTTPException(status_code=400, detail=f"Status invalido. Use: {', '.join(validos)}")
    v = buscar_por_id(db, visitante_id); v.status = novo_status
    db.commit(); db.refresh(v); return v


def deletar(db: Session, visitante_id: int):
    v = buscar_por_id(db, visitante_id)
    db.delete(v); db.commit()
