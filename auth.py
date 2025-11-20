import os
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

# Importamos la sesión de la BD
from database import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models import Ciudadano

# ¡AQUÍ ESTÁ EL CAMBIO!
# Importamos desde nuestro nuevo archivo de seguridad
from security import verificar_password 

# --- Configuración de Seguridad ---
SECRET_KEY = "tu-llave-secreta-debe-ser-muy-segura-y-larga"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# (Ya no definimos pwd_context ni get_password_hash aquí)

# El esquema de login
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")


async def crear_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Crea un nuevo token de sesión (JWT)."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_usuario_actual(
    token: str = Depends(oauth2_scheme), 
    db: AsyncSession = Depends(get_db_session)
) -> Ciudadano:
    """
    Dependencia de FastAPI para obtener el usuario de un token.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        dni: str = payload.get("sub")
        if dni is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    # Buscar al usuario en la BD
    query = select(Ciudadano).where(Ciudadano.dni == dni)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    return user

async def get_admin_actual(
    current_user: Ciudadano = Depends(get_usuario_actual)
) -> Ciudadano:
    """
    Dependencia que verifica que el usuario actual sea 'admin'.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: Se requieren permisos de administrador."
        )
    return current_user