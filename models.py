from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Enum, Date,
    JSON, event, Numeric, Boolean
)
from sqlalchemy.orm import relationship
from sqlalchemy.future import select
from sqlalchemy.sql import func
from datetime import datetime, date, timedelta
import enum

# ⚠️ IMPORTANTE: Usar Base desde database.py
from database import Base

# --- Enums (Enumeraciones) ---
class TipoTramiteEnum(enum.Enum):
    LICENCIA_OBRA = "LICENCIA_OBRA"
    LICENCIA_FUNCIONAMIENTO = "LICENCIA_FUNCIONAMIENTO" 
    PARTIDA_NACIMIENTO = "PARTIDA_NACIMIENTO"

class EstadoTramiteEnum(enum.Enum):
    PENDIENTE_PAGO = "PENDIENTE_PAGO"
    EN_EVALUACION = "EN_EVALUACION"
    OBSERVADO = "OBSERVADO"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"

class TipoDeudaEnum(enum.Enum):
    PREDIAL = "PREDIAL"
    ARBITRIOS = "ARBITRIOS"
    MULTA_TRANSITO = "MULTA_TRANSITO"
    LIMPIEZA_PUBLICA = "LIMPIEZA_PUBLICA"

class EstadoDeudaEnum(enum.Enum):
    PENDIENTE = "PENDIENTE"
    PAGADO = "PAGADO"
    VENCIDO = "VENCIDO"

class MetodoPagoEnum(enum.Enum):
    TARJETA = "TARJETA"
    YAPE = "YAPE"
    PLIN = "PLIN"

class EstadoPagoEnum(enum.Enum):
    PENDIENTE = "PENDIENTE"
    COMPLETADO = "COMPLETADO"
    FALLIDO = "FALLIDO"

# --- Modelos de Tabla ---

class Ciudadano(Base):
    __tablename__ = "ciudadano"
    
    id = Column(Integer, primary_key=True, index=True)
    dni = Column(String(8), unique=True, index=True, nullable=False)
    nombre = Column(String(255), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=True)
    telefono = Column(String(20), nullable=True)
    direccion = Column(String(255), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default='ciudadano')
    fecha_registro = Column(DateTime, default=func.now())
    
    # Relaciones
    tramites = relationship("Tramite", back_populates="ciudadano", cascade="all, delete-orphan")
    deudas = relationship("Deuda", back_populates="ciudadano", cascade="all, delete-orphan")

class Tramite(Base):
    __tablename__ = "tramite"
    
    id = Column(Integer, primary_key=True, index=True)
    expediente = Column(String(50), unique=True, index=True, nullable=False)
    tipo = Column(Enum(TipoTramiteEnum), nullable=False)
    estado = Column(Enum(EstadoTramiteEnum), default=EstadoTramiteEnum.PENDIENTE_PAGO)
    costo_total = Column(Numeric(10, 2), nullable=False, default=0.00)
    
    # ✅ CORRECCIÓN: detalles puede ser Text o JSON
    detalles = Column(Text, nullable=True)  # Cambiado de JSON a Text para mayor compatibilidad
    documentos = Column(JSON, nullable=True, default=list)
    
    fecha_creacion = Column(DateTime, default=func.now())
    fecha_actualizacion = Column(DateTime, default=func.now(), onupdate=func.now())
    
    ciudadano_id = Column(Integer, ForeignKey("ciudadano.id"), nullable=False)
    
    # Relaciones
    ciudadano = relationship("Ciudadano", back_populates="tramites")
    pagos = relationship("Pago", back_populates="tramite_asociado", cascade="all, delete-orphan")

class Deuda(Base):
    __tablename__ = "deuda"
    
    id = Column(Integer, primary_key=True, index=True)
    tipo = Column(Enum(TipoDeudaEnum), nullable=False)
    
    monto_base = Column(Numeric(10, 2), nullable=False)
    intereses_moratorios = Column(Numeric(10, 2), default=0.00)
    monto_total = Column(Numeric(10, 2), nullable=False)
    
    periodo = Column(String(50), nullable=True)
    fecha_vencimiento = Column(Date, nullable=False)
    estado = Column(Enum(EstadoDeudaEnum), default=EstadoDeudaEnum.PENDIENTE)
    
    # ✅ CORRECCIÓN CRÍTICA: esta_vencida debe ser Boolean, no String
    esta_vencida = Column(Boolean, default=False)
    
    ciudadano_id = Column(Integer, ForeignKey("ciudadano.id"), nullable=False)
    
    # Relaciones
    ciudadano = relationship("Ciudadano", back_populates="deudas")
    pagos = relationship("Pago", back_populates="deuda_asociada", cascade="all, delete-orphan")

class Pago(Base):
    __tablename__ = "pago"
    
    id = Column(Integer, primary_key=True, index=True)
    monto = Column(Numeric(10, 2), nullable=False)
    metodo = Column(Enum(MetodoPagoEnum), nullable=False)
    estado = Column(Enum(EstadoPagoEnum), default=EstadoPagoEnum.PENDIENTE)
    fecha_pago = Column(DateTime, default=func.now())
    comprobante_url = Column(String(255), nullable=True)
    
    tramite_id = Column(Integer, ForeignKey("tramite.id"), nullable=True)
    deuda_id = Column(Integer, ForeignKey("deuda.id"), nullable=True)
    
    # ✅ CORRECCIÓN: Nombres consistentes con los controllers
    tramite_asociado = relationship("Tramite", back_populates="pagos")
    deuda_asociada = relationship("Deuda", back_populates="pagos")

# --- Lógica de Auto-generación (Eventos) ---
@event.listens_for(Tramite, 'before_insert')
def set_expediente_costo(mapper, connection, target):
    """Genera un Nro de Expediente y asigna costo antes de crear un trámite."""
    
    now = datetime.now()
    result = connection.execute(
        select(func.count(Tramite.id)).where(
            func.strftime('%Y', Tramite.fecha_creacion) == str(now.year)
        )
    )
    count = result.scalar_one()
    
    tipo_corto = {
        TipoTramiteEnum.LICENCIA_OBRA: "LOB",
        TipoTramiteEnum.LICENCIA_FUNCIONAMIENTO: "LFU",
        TipoTramiteEnum.PARTIDA_NACIMIENTO: "PNA"
    }.get(target.tipo, "TRA")
    
    target.expediente = f"{now.year}-{count + 1:05d}-{tipo_corto}"

    # Asignar costos si no se han establecido
    if target.costo_total == 0:
        if target.tipo == TipoTramiteEnum.LICENCIA_OBRA:
            target.costo_total = 250.00
        elif target.tipo == TipoTramiteEnum.LICENCIA_FUNCIONAMIENTO:
            target.costo_total = 120.50
        elif target.tipo == TipoTramiteEnum.PARTIDA_NACIMIENTO:
            target.costo_total = 15.00
        else:
            target.costo_total = 10.00

@event.listens_for(Deuda, 'before_insert')
def set_monto_total_deuda(mapper, connection, target):
    """Asegura que el monto_total sea al menos el monto_base al crear."""
    if target.monto_total == 0.00:
        target.monto_total = target.monto_base + target.intereses_moratorios
    
    # Verificar si está vencida
    if target.fecha_vencimiento < date.today():
        target.esta_vencida = True
        if target.estado == EstadoDeudaEnum.PENDIENTE:
            target.estado = EstadoDeudaEnum.VENCIDO