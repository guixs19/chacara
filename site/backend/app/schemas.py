import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.security import sanitizar_texto, sanitizar_email, sanitizar_telefone


# =====================================================
# AUTH
# =====================================================
class RegistroInput(BaseModel):
    nome: str = Field(min_length=3, max_length=100)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=100)

    @field_validator("nome")
    @classmethod
    def _sanit_nome(cls, v: str) -> str:
        return sanitizar_texto(v, max_len=100)


class LoginInput(BaseModel):
    email: EmailStr
    senha: str
    chave_adm: str | None = None   # opcional, só ADM preenche


class RefreshInput(BaseModel):
    refresh_token: str


class UsuarioOut(BaseModel):
    id: int
    nome: str
    email: EmailStr
    role: str                       # "usuario" | "admin"

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    usuario: UsuarioOut
    token: str            # access (15 min)
    refresh_token: str    # refresh (7 dias)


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
        v = sanitizar_texto(v, max_len=100)
        if not re.fullmatch(r"[A-Za-z\u00C0-\u00FF\s]+", v):
            raise ValueError("Nome deve conter apenas letras")
        return v.strip()

    @field_validator("telefone")
    @classmethod
    def limpar_telefone(cls, v: str) -> str:
        so_digitos = sanitizar_telefone(v)
        if len(so_digitos) not in (10, 11):
            raise ValueError("Telefone deve ter 10 ou 11 dígitos")
        return so_digitos

    @field_validator("email")
    @classmethod
    def _sanit_email(cls, v: str) -> str:
        return sanitizar_email(v)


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


class VisitanteUpdate(BaseModel):
    """Atualização parcial (PUT) — só campos editáveis pelo ADM."""
    nome: str | None = Field(default=None, min_length=3, max_length=100)
    telefone: str | None = None
    email: EmailStr | None = None
    origem: str | None = Field(default=None, max_length=50)
    observacoes: str | None = Field(default=None, max_length=500)

    @field_validator("nome")
    @classmethod
    def _sanit_nome(cls, v):
        if v is None:
            return v
        v = sanitizar_texto(v, max_len=100)
        if not re.fullmatch(r"[A-Za-z\u00C0-\u00FF\s]+", v):
            raise ValueError("Nome deve conter apenas letras")
        return v.strip()

    @field_validator("telefone")
    @classmethod
    def _sanit_tel(cls, v):
        if v is None:
            return v
        so_digitos = sanitizar_telefone(v)
        if len(so_digitos) not in (10, 11):
            raise ValueError("Telefone deve ter 10 ou 11 dígitos")
        return so_digitos

    @field_validator("email")
    @classmethod
    def _sanit_email(cls, v):
        return sanitizar_email(v) if v is not None else v

    @field_validator("observacoes")
    @classmethod
    def _sanit_obs(cls, v):
        return sanitizar_texto(v, max_len=500) if v is not None else v


class VisitanteStatusUpdate(BaseModel):
    """PATCH /status — valida o enum no Pydantic."""
    status: Literal["novo", "contatado", "convertido", "descartado"]


# =====================================================
# RESERVA
# =====================================================
class ReservaInput(BaseModel):
    data_entrada: date
    data_saida: date
    num_hospedes: int = Field(default=1, ge=1, le=50)
    observacoes: str | None = Field(default=None, max_length=500)

    @field_validator("observacoes")
    @classmethod
    def _sanit_obs(cls, v):
        return sanitizar_texto(v, max_len=500) if v is not None else v

    @model_validator(mode="after")
    def validar_datas(self):
        if self.data_saida <= self.data_entrada:
            raise ValueError("Data de saída deve ser depois da entrada")
        return self


class AdminReservaInput(ReservaInput):
    """ADM cria reserva para um usuário específico."""
    usuario_id: int
    visitante_id: int | None = None


class ReservaOut(BaseModel):
    id: int
    usuario_id: int
    visitante_id: int | None = None
    data_entrada: date
    data_saida: date
    num_hospedes: int
    valor_total: float
    status: str
    observacoes: str | None = None

    model_config = {"from_attributes": True}


class ReservaResposta(BaseModel):
    mensagem: str
    reserva: ReservaOut