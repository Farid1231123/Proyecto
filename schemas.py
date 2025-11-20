from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import date, datetime
import enum

# ========================================
# ENUMS para Pydantic (deben coincidir con models.py)
# ========================================
class TipoTramiteEnum(str, enum.Enum):
    LICENCIA_OBRA = "LICENCIA_OBRA"
    LICENCIA_FUNCIONAMIENTO = "LICENCIA_FUNCIONAMIENTO"
    PARTIDA_NACIMIENTO = "PARTIDA_NACIMIENTO"

class EstadoTramiteEnum(str, enum.Enum):
    PENDIENTE_PAGO = "PENDIENTE_PAGO"
    EN_EVALUACION = "EN_EVALUACION"
    OBSERVADO = "OBSERVADO"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"

class TipoDeudaEnum(str, enum.Enum):
    PREDIAL = "PREDIAL"
    ARBITRIOS = "ARBITRIOS"
    MULTA_TRANSITO = "MULTA_TRANSITO"
    LIMPIEZA_PUBLICA = "LIMPIEZA_PUBLICA"

class EstadoDeudaEnum(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    PAGADO = "PAGADO"
    VENCIDO = "VENCIDO"

class MetodoPagoEnum(str, enum.Enum):
    TARJETA = "TARJETA"
    YAPE = "YAPE"
    PLIN = "PLIN"

class EstadoPagoEnum(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    COMPLETADO = "COMPLETADO"
    FALLIDO = "FALLIDO"

# ========================================
# SCHEMAS DE CIUDADANO
# ========================================
class CiudadanoBase(BaseModel):
    dni: str
    nombre: str
    email: Optional[EmailStr] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    
    @field_validator('dni')
    @classmethod
    def validate_dni(cls, v):
        if not v.isdigit() or len(v) != 8:
            raise ValueError('DNI debe tener exactamente 8 dígitos')
        return v

class CiudadanoCreate(CiudadanoBase):
    password: str

class Ciudadano(CiudadanoBase):
    id: int
    role: str
    fecha_registro: datetime
    
    class Config:
        from_attributes = True

class CiudadanoReniecData(BaseModel):
    nombre: str
    dni: str
    direccion: Optional[str] = None

class CiudadanoReniec(BaseModel):
    success: bool
    data: Optional[CiudadanoReniecData] = None

# ========================================
# SCHEMAS DE TRÁMITE
# ========================================
class TramiteBase(BaseModel):
    tipo: TipoTramiteEnum
    detalles: Optional[Dict[str, Any]] = None

class TramiteCreate(TramiteBase):
    dni_ciudadano: str
    
    @field_validator('dni_ciudadano')
    @classmethod
    def validate_dni(cls, v):
        if not v.isdigit() or len(v) != 8:
            raise ValueError('DNI debe tener exactamente 8 dígitos')
        return v

class Tramite(TramiteBase):
    id: int
    expediente: str
    estado: EstadoTramiteEnum
    costo_total: Decimal
    ciudadano_id: int
    documentos: Optional[List[str]] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    
    class Config:
        from_attributes = True

# ========================================
# SCHEMAS DE DEUDA
# ========================================
class DeudaBase(BaseModel):
    tipo: TipoDeudaEnum
    monto_base: Decimal
    periodo: Optional[str] = None
    fecha_vencimiento: date
    
class Deuda(DeudaBase):
    id: int
    intereses_moratorios: Decimal
    monto_total: Decimal
    esta_vencida: bool
    estado: EstadoDeudaEnum
    ciudadano_id: int
    
    class Config:
        from_attributes = True

class DeudaTributaria(BaseModel):
    fuente: str = "SUNAT"
    descripcion: str
    monto: Decimal
    periodo: str

class ConsultaDeudaRequest(BaseModel):
    dni: str
    
    @field_validator('dni')
    @classmethod
    def validate_dni(cls, v):
        if not v.isdigit() or len(v) != 8:
            raise ValueError('DNI debe tener exactamente 8 dígitos')
        return v

class ConsultaDeudaResponse(BaseModel):
    deudasMunicipales: List[Deuda]
    deudasTributarias: List[DeudaTributaria]
    totalGeneral: Decimal

# ========================================
# SCHEMAS DE PAGO
# ========================================
class PagoRequest(BaseModel):
    monto: Decimal
    metodo: MetodoPagoEnum

class PlanPagosRequest(BaseModel):
    numero_cuotas: int
    
    @field_validator('numero_cuotas')
    @classmethod
    def validate_cuotas(cls, v):
        if v < 1 or v > 12:
            raise ValueError('El número de cuotas debe estar entre 1 y 12')
        return v

class PagoResponse(BaseModel):
    id: int
    estado: EstadoPagoEnum
    monto: Decimal
    metodo: MetodoPagoEnum
    mensaje: str
    tramite_expediente: Optional[str] = None
    deuda_id: Optional[int] = None
    comprobante_url: Optional[str] = None

    class Config:
        from_attributes = True

# ========================================
# SCHEMAS DE ADMIN
# ========================================
class TramiteAdminResponse(BaseModel):
    id: int
    expediente: str
    tipo: TipoTramiteEnum  # ✅ Usar el enum de Pydantic
    estado: EstadoTramiteEnum  # ✅ Usar el enum de Pydantic
    costo_total: Decimal
    detalles: Optional[Dict[str, Any]] = None
    documentos: Optional[List[str]] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    ciudadano_id: int
    ciudadano_nombre: str
    ciudadano_dni: str
    
    class Config:
        from_attributes = True
    
    class Config:
        from_attributes = True

class CiudadanoCreateAdmin(BaseModel):
    dni: str
    nombre: str
    email: Optional[EmailStr] = None
    password: str 
    role: str = 'ciudadano'
    
    @field_validator('dni')
    @classmethod
    def validate_dni(cls, v):
        if not v.isdigit() or len(v) != 8:
            raise ValueError('DNI debe tener exactamente 8 dígitos')
        return v
    
    @field_validator('role')
    @classmethod
    def validate_role(cls, v):
        if v not in ['ciudadano', 'admin']:
            raise ValueError('Role debe ser "ciudadano" o "admin"')
        return v

class CiudadanoAdminView(BaseModel):
    id: int
    dni: str
    nombre: str
    email: Optional[EmailStr] = None
    role: str
    fecha_registro: datetime
    
    class Config:
        from_attributes = True

# ========================================
# SCHEMAS DE AUTENTICACIÓN
# ========================================
class Token(BaseModel):
    access_token: str
    token_type: str
    user: Ciudadano

class LoginRequest(BaseModel):
    username: str
    password: str

# ========================================
# SCHEMAS DE IA
# ========================================
class AIChatRequest(BaseModel):
    prompt: str

class AIChatResponse(BaseModel):
    response: str

# ========================================
# FUNCIONES DE CONVERSIÓN
# ========================================
def convert_tramite_to_admin_response(tramite, ciudadano_nombre: str, ciudadano_dni: str) -> TramiteAdminResponse:
    """Convierte un modelo Tramite a TramiteAdminResponse"""
    return TramiteAdminResponse(
        id=tramite.id,
        expediente=tramite.expediente,
        tipo=TipoTramiteEnum(tramite.tipo.value),
        estado=EstadoTramiteEnum(tramite.estado.value),
        costo_total=tramite.costo_total,
        detalles=tramite.detalles or {},
        documentos=tramite.documentos or [],
        fecha_creacion=tramite.fecha_creacion,
        fecha_actualizacion=tramite.fecha_actualizacion,
        ciudadano_id=tramite.ciudadano_id,
        ciudadano_nombre=ciudadano_nombre,
        ciudadano_dni=ciudadano_dni
    )