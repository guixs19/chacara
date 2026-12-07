from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.controllers import visitante_controller
from app.database import get_db
from app.dependencies import autenticar, autorizar
from app.schemas import (
    VisitanteInput,
    VisitanteOut,
    VisitanteResposta,
    VisitanteStatusUpdate,
    VisitanteUpdate,
)

router = APIRouter(prefix="/visitantes", tags=["Visitantes"])


# ---------- PÚBLICO (lead do site) ----------
@router.post("/", response_model=VisitanteResposta, status_code=201)
def cadastrar(dados: VisitanteInput, db: Session = Depends(get_db)):
    return visitante_controller.cadastrar(db, dados)


# ---------- AUTENTICADO (leitura) ----------
@router.get("/", response_model=list[VisitanteOut])
def listar(
    db: Session = Depends(get_db),
    _=Depends(autenticar),
    status_filtro: str | None = Query(None, alias="status"),
    limite: int = Query(100, ge=1, le=500),
):
    return visitante_controller.listar(db, status=status_filtro, limite=limite)


@router.get("/estatisticas")
def estatisticas(db: Session = Depends(get_db), _=Depends(autenticar)):
    return visitante_controller.estatisticas(db)


@router.get("/{visitante_id}", response_model=VisitanteOut)
def buscar(visitante_id: int, db: Session = Depends(get_db), _=Depends(autenticar)):
    return visitante_controller.buscar_por_id(db, visitante_id)


# ---------- ADM (escrita) ----------
@router.put("/{visitante_id}", response_model=VisitanteOut)
def atualizar_dados(
    visitante_id: int,
    dados: VisitanteUpdate,
    db: Session = Depends(get_db),
    _=Depends(autorizar("admin")),
):
    return visitante_controller.atualizar_dados(
        db, visitante_id, dados.model_dump(exclude_unset=True)
    )


@router.patch("/{visitante_id}/status", response_model=VisitanteOut)
def atualizar_status(
    visitante_id: int,
    dados: VisitanteStatusUpdate,
    db: Session = Depends(get_db),
    _=Depends(autorizar("admin")),
):
    return visitante_controller.atualizar_status(db, visitante_id, dados.status)


@router.delete("/{visitante_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar(visitante_id: int, db: Session = Depends(get_db), _=Depends(autorizar("admin"))):
    visitante_controller.deletar(db, visitante_id)
    return None