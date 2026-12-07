from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


# =====================================================
# USUÁRIO (login / dono da reserva)
# =====================================================
class Usuario(Base):
    __tablename__ = "usuarios"

    id         = Column(Integer, primary_key=True, index=True)
    nome       = Column(String(100), nullable=False)
    email      = Column(String(255), unique=True, index=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    role       = Column(String(20), default="usuario", nullable=False)  # usuario | admin
    criado_em  = Column(DateTime(timezone=True), server_default=func.now())

    # Um usuário pode ter várias reservas
    reservas = relationship(
        "Reserva",
        back_populates="usuario",
        cascade="all, delete-orphan",
    )


# =====================================================
# VISITANTE (lead captado pelo formulário)
# =====================================================
class Visitante(Base):
    __tablename__ = "visitantes"

    id          = Column(Integer, primary_key=True, index=True)
    nome        = Column(String(100), nullable=False)
    telefone    = Column(String(20), nullable=False)
    email       = Column(String(255), unique=True, index=True, nullable=False)
    origem      = Column(String(50), default="site", nullable=False)
    status      = Column(String(20), default="novo", nullable=False)  # novo|contatado|convertido|descartado
    observacoes = Column(String(500), nullable=True)
    criado_em   = Column(DateTime(timezone=True), server_default=func.now())

    # Um visitante pode ter várias reservas (opcional, via visitante_id)
    reservas = relationship(
        "Reserva",
        back_populates="visitante",
    )


# =====================================================
# RESERVA (dono = Usuario; visitante é opcional)
# =====================================================
class Reserva(Base):
    __tablename__ = "reservas"

    id           = Column(Integer, primary_key=True, index=True)
    usuario_id   = Column(Integer, ForeignKey("usuarios.id"), nullable=False)   # dono
    visitante_id = Column(Integer, ForeignKey("visitantes.id"), nullable=True)  # opcional

    data_entrada = Column(Date, nullable=False)
    data_saida   = Column(Date, nullable=False)
    num_hospedes = Column(Integer, default=1, nullable=False)
    valor_total  = Column(Float, nullable=False)

    status       = Column(String(20), default="pendente", nullable=False)
    # pendente | confirmada | cancelada | concluida

    observacoes  = Column(String(500), nullable=True)
    criado_em    = Column(DateTime(timezone=True), server_default=func.now())

    # Relacionamentos inversos (back_populates precisa bater dos dois lados)
    usuario   = relationship("Usuario", back_populates="reservas")
    visitante = relationship("Visitante", back_populates="reservas")