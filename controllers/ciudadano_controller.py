from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

# Importamos las dependencias de la Base de Datos
from database import get_db_session
from models import Ciudadano
from schemas import Ciudadano as CiudadanoSchema # Usamos 'as' para evitar conflicto de nombres

# Importamos el servicio de RENIEC
from services.integrations import IntegracionReniec

router = APIRouter(
    prefix="/api/v1/ciudadanos",
    tags=["Ciudadanos"]
)

@router.get("/validar/{dni}", response_model=CiudadanoSchema)
async def validar_dni_reniec(
    dni: str, 
    db: AsyncSession = Depends(get_db_session) # <-- Esta línea inyecta la sesión
):
    """
    HU-014: Valida la identidad de un ciudadano.
    1. Busca en la BD local.
    2. Si no existe, busca en RENIEC (simulado).
    3. Si RENIEC lo encuentra, lo guarda en la BD local.
    """
    
    if not dni.isdigit() or len(dni) != 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El DNI debe contener 8 dígitos numéricos."
        )
        
    # === LA CORRECCIÓN ===
    # 'db' SÍ es la sesión, por lo que db.execute SÍ existe.
    query = select(Ciudadano).where(Ciudadano.dni == dni)
    result = await db.execute(query) # <-- Esta era la línea 39 que fallaba
    ciudadano_db = result.scalar_one_or_none()
    
    if ciudadano_db:
        print(f"Ciudadano {dni} encontrado en la BD local.")
        return ciudadano_db

    print(f"Ciudadano {dni} no encontrado localmente. Consultando RENIEC...")
    reniec_result = await IntegracionReniec.validar_dni(dni)
    
    if not reniec_result.success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró al ciudadano en RENIEC."
        )
        
    reniec_data = reniec_result.data
    
    nuevo_ciudadano = Ciudadano(
        dni=reniec_data.dni,
        nombre=reniec_data.nombre,
        direccion=reniec_data.direccion,
        email=None, 
        telefono=None
    )
    
    try:
        db.add(nuevo_ciudadano)
        await db.flush() 
        await db.refresh(nuevo_ciudadano)
        
        print(f"Ciudadano {dni} ('{reniec_data.nombre}') guardado en la BD.")
        return nuevo_ciudadano
        
    except Exception as e:
        print(f"Error al guardar nuevo ciudadano: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al registrar al ciudadano en la base de datos."
        )