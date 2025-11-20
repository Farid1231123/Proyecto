from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from typing import List
from datetime import datetime, timedelta
import io

from database import get_db_session
from models import Ciudadano, Tramite, Pago, EstadoTramiteEnum, EstadoPagoEnum
from schemas import CiudadanoCreateAdmin, CiudadanoAdminView
from auth import get_admin_actual

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Administrador"],
    dependencies=[Depends(get_admin_actual)]
)

# ========================================
# GESTIÓN DE USUARIOS
# ========================================

@router.post("/ciudadanos", response_model=CiudadanoAdminView, status_code=status.HTTP_201_CREATED)
async def admin_crear_ciudadano(
    ciudadano_in: CiudadanoCreateAdmin,
    db: AsyncSession = Depends(get_db_session)
):
    """
    [ADMIN] Crea un nuevo ciudadano (o admin) en el sistema.
    
    HU-010: Gestión de usuarios
    """
    # Importar dentro de la función para evitar importación circular
    from security import get_password_hash
    
    print(f"👤 POST /api/v1/admin/ciudadanos")
    print(f"   DNI: {ciudadano_in.dni}, Rol: {ciudadano_in.role}")
    
    query = select(Ciudadano).where(Ciudadano.dni == ciudadano_in.dni)
    result = await db.execute(query)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un ciudadano con este DNI."
        )
        
    hashed_password = get_password_hash(ciudadano_in.password)
    
    nuevo_ciudadano = Ciudadano(
        dni=ciudadano_in.dni,
        nombre=ciudadano_in.nombre,
        email=ciudadano_in.email,
        hashed_password=hashed_password,
        role=ciudadano_in.role
    )
    db.add(nuevo_ciudadano)
    await db.commit()
    await db.refresh(nuevo_ciudadano)
    
    print(f"   ✓ Usuario creado: {nuevo_ciudadano.nombre}")
    
    return nuevo_ciudadano

@router.get("/ciudadanos", response_model=List[CiudadanoAdminView])
async def admin_get_todos_los_ciudadanos(db: AsyncSession = Depends(get_db_session)):
    """
    [ADMIN] Obtiene una lista de todos los ciudadanos registrados.
    
    HU-010: Listado de usuarios
    """
    print(f"📋 GET /api/v1/admin/ciudadanos")
    
    query = select(Ciudadano).order_by(Ciudadano.nombre)
    result = await db.execute(query)
    ciudadanos = result.scalars().all()
    
    print(f"   ✓ Total usuarios: {len(ciudadanos)}")
    
    return ciudadanos

@router.post("/usuarios/{dni}/reset-password")
async def admin_reset_password(
    dni: str,
    db: AsyncSession = Depends(get_db_session)
):
    """
    [ADMIN] Resetea la contraseña de un usuario a una temporal.
    
    HU-010: Resetear contraseña
    """
    from security import get_password_hash
    import secrets
    
    print(f"🔑 POST /api/v1/admin/usuarios/{dni}/reset-password")
    
    query = select(Ciudadano).where(Ciudadano.dni == dni)
    result = await db.execute(query)
    ciudadano = result.scalar_one_or_none()
    
    if not ciudadano:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario con DNI {dni} no encontrado."
        )
    
    # Generar contraseña temporal
    nueva_password = secrets.token_urlsafe(8)
    ciudadano.hashed_password = get_password_hash(nueva_password)
    
    await db.commit()
    
    print(f"   ✓ Contraseña reseteada para: {ciudadano.nombre}")
    
    return {
        "message": "Contraseña reseteada exitosamente",
        "password": nueva_password,
        "dni": dni
    }

@router.get("/export/ciudadanos.sql")
async def admin_exportar_ciudadanos_sql(db: AsyncSession = Depends(get_db_session)):
    """
    [ADMIN] Exporta la tabla de ciudadanos como un archivo .sql
    
    HU-010: Exportar base de datos
    """
    print(f"💾 GET /api/v1/admin/export/ciudadanos.sql")
    
    query = select(Ciudadano)
    result = await db.execute(query)
    ciudadanos = result.scalars().all()
    
    output = io.StringIO()
    output.write("-- Backup de la tabla 'ciudadano' --\n")
    output.write(f"-- Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} --\n\n")
    
    for c in ciudadanos:
        dni = c.dni.replace("'", "''")
        nombre = c.nombre.replace("'", "''")
        email = f"'{c.email.replace("'", "''")}'" if c.email else "NULL"
        password = c.hashed_password.replace("'", "''")
        role = c.role.replace("'", "''")
        
        output.write(
            f"INSERT INTO ciudadano (dni, nombre, email, hashed_password, role) "
            f"VALUES ('{dni}', '{nombre}', {email}, '{password}', '{role}');\n"
        )
    
    sql_data = output.getvalue()
    output.close()
    
    print(f"   ✓ SQL generado: {len(ciudadanos)} registros")
    
    return Response(
        content=sql_data,
        media_type="application/sql",
        headers={"Content-Disposition": "attachment; filename=backup_ciudadanos.sql"}
    )

# ========================================
# ESTADÍSTICAS DEL DASHBOARD
# ========================================

@router.get("/stats")
async def admin_obtener_estadisticas(db: AsyncSession = Depends(get_db_session)):
    """
    [ADMIN] Obtiene estadísticas del dashboard general:
    - Trámites ingresados hoy
    - Trámites pendientes
    - Recaudación del día
    
    HU-004: Dashboard administrativo
    """
    print(f"📊 GET /api/v1/admin/stats")
    
    hoy_inicio = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    hoy_fin = hoy_inicio + timedelta(days=1)
    
    # 1. Trámites ingresados hoy
    query_tramites_hoy = select(func.count(Tramite.id)).where(
        Tramite.fecha_creacion >= hoy_inicio,
        Tramite.fecha_creacion < hoy_fin
    )
    result = await db.execute(query_tramites_hoy)
    tramites_hoy = result.scalar() or 0
    
    # 2. Trámites pendientes (todos los estados que no son FINALIZADO/RECHAZADO)
    query_pendientes = select(func.count(Tramite.id)).where(
        Tramite.estado.in_([
            EstadoTramiteEnum.PENDIENTE_PAGO,
            EstadoTramiteEnum.EN_EVALUACION,
            EstadoTramiteEnum.OBSERVADO,
            EstadoTramiteEnum.APROBADO
        ])
    )
    result = await db.execute(query_pendientes)
    tramites_pendientes = result.scalar() or 0
    
    # 3. Recaudación del día
    query_recaudacion = select(func.sum(Pago.monto)).where(
        Pago.fecha_pago >= hoy_inicio,
        Pago.fecha_pago < hoy_fin,
        Pago.estado == EstadoPagoEnum.COMPLETADO
    )
    result = await db.execute(query_recaudacion)
    recaudacion_hoy = result.scalar() or 0.0
    
    print(f"   ✓ Trámites hoy: {tramites_hoy}")
    print(f"   ✓ Pendientes: {tramites_pendientes}")
    print(f"   ✓ Recaudación: S/ {recaudacion_hoy}")
    
    return {
        "tramitesHoy": tramites_hoy,
        "tramitesPendientes": tramites_pendientes,
        "recaudacionHoy": float(recaudacion_hoy)
    }