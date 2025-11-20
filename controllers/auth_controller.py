from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from database import get_db_session
from models import Ciudadano
from auth import crear_access_token, verificar_password, get_usuario_actual

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Autenticación"]
)

@router.post("/login")
async def login_para_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: AsyncSession = Depends(get_db_session)
):
    """
    Endpoint de Login.
    FastAPI usa OAuth2PasswordRequestForm para recibir 'username' y 'password'.
    Usaremos el campo 'username' para nuestro 'dni'.
    """
    dni = form_data.username
    password = form_data.password
    
    # 1. Buscar al usuario por DNI
    query = select(Ciudadano).where(Ciudadano.dni == dni)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    # 2. Verificar que exista y que la contraseña sea correcta
    if not user or not user.hashed_password or not verificar_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="DNI o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    # 3. Crear el token JWT
    access_token = await crear_access_token(
        data={"sub": user.dni, "role": user.role}
    )
    
    # Devolvemos el token y los datos del usuario (como en el JS de 'xddddd.docx')
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "user": {
            "dni": user.dni,
            "name": user.nombre,
            "role": user.role
        }
    }

@router.get("/me", response_model=dict)
async def read_users_me(current_user: Ciudadano = Depends(get_usuario_actual)):
    """
    Endpoint protegido. Devuelve el usuario actual si el token es válido.
    """
    return {
        "dni": current_user.dni,
        "name": current_user.nombre,
        "role": current_user.role,
        "email": current_user.email
    }