from fastapi import (
    APIRouter, Depends, HTTPException, status, 
    UploadFile, File
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import List
from datetime import datetime
import random
import string
from decimal import Decimal
import os
import shutil

from database import get_db_session
from models import Tramite, Ciudadano
from models import EstadoTramiteEnum as ModelEstadoTramite
from models import TipoTramiteEnum as ModelTipoTramite
from schemas import (
    TramiteCreate, 
    Tramite as TramiteSchema, 
    TramiteAdminResponse,
    EstadoTramiteEnum,
    TipoTramiteEnum
)
from auth import get_admin_actual, get_usuario_actual

router = APIRouter(
    prefix="/api/v1/tramites",
    tags=["Trámites"]
)

UPLOADS_DIR = "static/uploads"

# Asegurarse de que el directorio existe
os.makedirs(UPLOADS_DIR, exist_ok=True)

# ========================================
# FUNCIONES AUXILIARES
# ========================================

def generar_expediente():
    """Genera un número de expediente único"""
    letras = ''.join(random.choices(string.ascii_uppercase, k=3))
    numeros = ''.join(random.choices(string.digits, k=5))
    return f"{letras}-{numeros}"

def calcular_costo_tramite(tipo: str) -> Decimal:
    """Calcula el costo basado en el tipo de trámite"""
    costos = {
        "LICENCIA_OBRA": Decimal("250.00"),
        "LICENCIA_FUNCIONAMIENTO": Decimal("120.50"),
        "PARTIDA_NACIMIENTO": Decimal("15.00"),
    }
    return costos.get(tipo, Decimal("50.00"))

def convertir_tipo_schema_a_model(schema_tipo):
    """
    Convierte el enum del schema (API) al enum del modelo (BD)
    Schema: "LICENCIA_OBRA" -> Model: TipoTramiteEnum.LICENCIA_OBRA
    """
    mapping = {
        "LICENCIA_OBRA": ModelTipoTramite.LICENCIA_OBRA,
        "LICENCIA_FUNCIONAMIENTO": ModelTipoTramite.LICENCIA_FUNCIONAMIENTO,
        "PARTIDA_NACIMIENTO": ModelTipoTramite.PARTIDA_NACIMIENTO,
    }
    return mapping.get(schema_tipo.value, ModelTipoTramite.LICENCIA_OBRA)

# ========================================
# SCHEMAS INTERNOS
# ========================================

class ActualizarEstadoRequest(BaseModel):
    estado: str
    observaciones: str = None

# ========================================
# ENDPOINTS - CIUDADANO
# ========================================

@router.post("/", response_model=TramiteSchema, status_code=status.HTTP_201_CREATED)
async def crear_tramite(
    tramite_in: TramiteCreate, 
    db: AsyncSession = Depends(get_db_session)
):
    """
    Crea un nuevo trámite para un ciudadano.
    
    HU-006: Pago seguro en línea
    Paso 1: Seleccionar el trámite y crear el expediente
    """
    print(f"📨 POST /api/v1/tramites/")
    print(f"   Tipo recibido: {tramite_in.tipo} (valor: {tramite_in.tipo.value})")
    
    # Buscar el ciudadano
    query_ciudadano = select(Ciudadano).where(Ciudadano.dni == tramite_in.dni_ciudadano)
    result_ciudadano = await db.execute(query_ciudadano)
    ciudadano_db = result_ciudadano.scalar_one_or_none()
    
    if not ciudadano_db:
        raise HTTPException(
            status_code=404, 
            detail=f"Ciudadano con DNI {tramite_in.dni_ciudadano} no encontrado."
        )
    
    # Calcular costo y generar expediente
    costo = calcular_costo_tramite(tramite_in.tipo.value)
    expediente = generar_expediente()
    
    # Convertir el enum del schema al enum del modelo
    tipo_model = convertir_tipo_schema_a_model(tramite_in.tipo)
    
    # Crear el trámite
    nuevo_tramite = Tramite(
        ciudadano_id=ciudadano_db.id,
        expediente=expediente,
        tipo=tipo_model,
        costo_total=costo,
        estado=ModelEstadoTramite.PENDIENTE_PAGO,
        detalles=tramite_in.detalles,
        documentos=[]
    )
    
    db.add(nuevo_tramite)
    await db.commit()
    await db.refresh(nuevo_tramite)
    
    print(f"   ✓ Trámite creado: {expediente} - Costo: S/ {costo}")
    
    return nuevo_tramite

@router.post("/{tramite_id}/upload-documentos", response_model=TramiteSchema)
async def upload_tramite_documentos(
    tramite_id: int,
    files: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Sube documentos para un trámite específico.
    
    HU-006: Pago seguro en línea
    Paso 2: Adjuntar documentos requeridos
    """
    print(f"📎 POST /api/v1/tramites/{tramite_id}/upload-documentos")
    
    query = select(Tramite).where(Tramite.id == tramite_id)
    result = await db.execute(query)
    tramite_db = result.scalar_one_or_none()

    if not tramite_db:
        raise HTTPException(status_code=404, detail="Trámite no encontrado")

    if tramite_db.estado != ModelEstadoTramite.PENDIENTE_PAGO:
        raise HTTPException(
            status_code=400, 
            detail=f"Este trámite está en estado {tramite_db.estado.value} y no puede recibir documentos."
        )

    rutas_guardadas = tramite_db.documentos or []
    
    for file in files:
        # Validar tipo de archivo
        allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Tipo de archivo no permitido: {file_ext}. Solo se permiten: {', '.join(allowed_extensions)}"
            )
        
        # Crear nombre seguro para el archivo
        safe_filename = f"{tramite_id}_{tramite_db.expediente}_{file.filename.replace(' ', '_')}"
        file_path = os.path.join(UPLOADS_DIR, safe_filename)
        
        try:
            # Guardar el archivo
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            rutas_guardadas.append(f"/uploads/{safe_filename}")
            print(f"   ✓ Archivo guardado: {safe_filename}")
            
        except Exception as e:
            print(f"   ✗ Error al guardar archivo: {e}")
            raise HTTPException(status_code=500, detail=f"Error al guardar el archivo: {str(e)}")
        finally:
            file.file.close()

    # Actualizar la lista de documentos
    tramite_db.documentos = rutas_guardadas
    await db.commit()
    await db.refresh(tramite_db)
    
    print(f"   ✓ Total documentos: {len(rutas_guardadas)}")
    
    return tramite_db

@router.get("/expediente/{expediente_nro}", response_model=TramiteSchema)
async def consultar_tramite_por_expediente(
    expediente_nro: str,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Consulta un trámite por su número de expediente.
    
    HU-006: Pago seguro en línea
    Paso 4: Consultar estado del trámite después del pago
    """
    print(f"🔍 GET /api/v1/tramites/expediente/{expediente_nro}")
    
    query = select(Tramite).where(Tramite.expediente == expediente_nro)
    result = await db.execute(query)
    tramite_db = result.scalar_one_or_none()
    
    if not tramite_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Expediente {expediente_nro} no encontrado."
        )
    
    print(f"   ✓ Expediente encontrado: {tramite_db.estado.value}")
    
    return tramite_db

@router.get("/usuario/{dni}", response_model=List[TramiteSchema])
async def obtener_tramites_por_usuario(
    dni: str,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Obtiene todos los trámites de un ciudadano específico.
    
    HU-006: Consultar mis trámites
    """
    print(f"🔍 GET /api/v1/tramites/usuario/{dni}")
    
    # Buscar el ciudadano
    query_ciudadano = select(Ciudadano).where(Ciudadano.dni == dni)
    result = await db.execute(query_ciudadano)
    ciudadano = result.scalar_one_or_none()
    
    if not ciudadano:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ciudadano con DNI {dni} no encontrado."
        )
    
    # Buscar todos los trámites del ciudadano
    query = (
        select(Tramite)
        .where(Tramite.ciudadano_id == ciudadano.id)
        .order_by(Tramite.fecha_creacion.desc())
    )
    
    result = await db.execute(query)
    tramites = result.scalars().all()
    
    print(f"   ✓ Trámites encontrados: {len(tramites)}")
    
    return tramites

# ========================================
# ENDPOINTS - ADMINISTRADOR
# ========================================

@router.get("/admin/all", response_model=List[TramiteAdminResponse])
async def get_todos_los_tramites(
    db: AsyncSession = Depends(get_db_session),
    admin_user: Ciudadano = Depends(get_admin_actual)
):
    """
    [ADMIN] Obtiene una lista de TODOS los trámites de TODOS los ciudadanos.
    
    HU-005: Gestor de Trámites del Trabajador
    """
    print(f"👨‍💼 GET /api/v1/tramites/admin/all (Admin: {admin_user.nombre})")
    
    query = (
        select(Tramite)
        .options(selectinload(Tramite.ciudadano))
        .order_by(Tramite.fecha_creacion.desc())
    )

    result = await db.execute(query)
    tramites_db = result.scalars().all()

    response_list = []
    for tramite in tramites_db:
        response_list.append(
            TramiteAdminResponse(
                id=tramite.id,
                expediente=tramite.expediente,
                tipo=TipoTramiteEnum(tramite.tipo.value),
                estado=EstadoTramiteEnum(tramite.estado.value),
                costo_total=tramite.costo_total,
                ciudadano_id=tramite.ciudadano_id,
                documentos=tramite.documentos,
                detalles=tramite.detalles,
                fecha_creacion=tramite.fecha_creacion,
                fecha_actualizacion=tramite.fecha_actualizacion,
                ciudadano_nombre=tramite.ciudadano.nombre,
                ciudadano_dni=tramite.ciudadano.dni
            )
        )
    
    print(f"   ✓ Total trámites: {len(response_list)}")
    
    return response_list

@router.get("/{tramite_id}", response_model=TramiteAdminResponse)
async def obtener_tramite_por_id(
    tramite_id: int,
    db: AsyncSession = Depends(get_db_session),
    admin_user: Ciudadano = Depends(get_admin_actual)
):
    """
    [ADMIN] Obtiene un trámite específico por ID con información del ciudadano.
    
    HU-005: Revisar trámite individual
    """
    print(f"🔍 GET /api/v1/tramites/{tramite_id}")
    
    query = (
        select(Tramite)
        .options(selectinload(Tramite.ciudadano))
        .where(Tramite.id == tramite_id)
    )
    
    result = await db.execute(query)
    tramite = result.scalar_one_or_none()
    
    if not tramite:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trámite con ID {tramite_id} no encontrado."
        )
    
    return TramiteAdminResponse(
        id=tramite.id,
        expediente=tramite.expediente,
        tipo=TipoTramiteEnum(tramite.tipo.value),
        estado=EstadoTramiteEnum(tramite.estado.value),
        costo_total=tramite.costo_total,
        ciudadano_id=tramite.ciudadano_id,
        documentos=tramite.documentos,
        detalles=tramite.detalles,
        fecha_creacion=tramite.fecha_creacion,
        fecha_actualizacion=tramite.fecha_actualizacion,
        ciudadano_nombre=tramite.ciudadano.nombre,
        ciudadano_dni=tramite.ciudadano.dni
    )

@router.put("/{tramite_id}/estado", response_model=TramiteSchema)
async def actualizar_estado_tramite(
    tramite_id: int,
    request: ActualizarEstadoRequest,
    db: AsyncSession = Depends(get_db_session),
    admin_user: Ciudadano = Depends(get_admin_actual)
):
    """
    [ADMIN] Actualiza el estado de un trámite y agrega observaciones.
    
    HU-005: Gestión de estados de trámites
    """
    print(f"📝 PUT /api/v1/tramites/{tramite_id}/estado")
    print(f"   Nuevo estado: {request.estado}")
    print(f"   Observaciones: {request.observaciones}")
    
    # Buscar el trámite
    query = select(Tramite).where(Tramite.id == tramite_id)
    result = await db.execute(query)
    tramite = result.scalar_one_or_none()
    
    if not tramite:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trámite con ID {tramite_id} no encontrado."
        )
    
    # Validar que el estado sea válido
    estados_validos = [e.value for e in ModelEstadoTramite]
    if request.estado not in estados_validos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Estado inválido. Valores permitidos: {', '.join(estados_validos)}"
        )
    
    # Actualizar el estado
    tramite.estado = ModelEstadoTramite(request.estado)
    
    # Si hay observaciones, agregarlas a los detalles
    if request.observaciones:
        detalles_actuales = tramite.detalles or ""
        tramite.detalles = f"{detalles_actuales}\n\n[{datetime.now().strftime('%Y-%m-%d %H:%M')}] Observación del admin ({admin_user.nombre}): {request.observaciones}"
    
    await db.commit()
    await db.refresh(tramite)
    
    print(f"   ✓ Estado actualizado a: {tramite.estado.value}")
    
    return tramite