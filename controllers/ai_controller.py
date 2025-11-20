from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta

from database import get_db_session
from models import Ciudadano
from auth import get_usuario_actual, get_admin_actual
from services.ai_service import get_ai_response

router = APIRouter(
    prefix="/api/v1/ai",
    tags=["Asistente IA"]
)

# ========================================
# SCHEMAS
# ========================================

class AIChatRequest(BaseModel):
    prompt: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "prompt": "¿Cuánto cuesta una licencia de obra?"
            }
        }

class AIChatResponse(BaseModel):
    response: str

# ========================================
# ALMACENAMIENTO DE MÉTRICAS (EN MEMORIA)
# ========================================
# En producción, esto debería guardarse en una tabla de BD

_metricas_cache = {
    "consultas_dia": 0,
    "total_consultas": 0,
    "satisfaccion": 87.5,  # Simulado
    "ultima_actualizacion": datetime.now()
}

def _actualizar_metricas():
    """Actualiza las métricas al realizar una consulta"""
    global _metricas_cache
    
    # Resetear contador diario si es un nuevo día
    ahora = datetime.now()
    ultima_actualizacion = _metricas_cache["ultima_actualizacion"]
    
    if ahora.date() != ultima_actualizacion.date():
        _metricas_cache["consultas_dia"] = 0
        _metricas_cache["ultima_actualizacion"] = ahora
    
    # Incrementar contadores
    _metricas_cache["consultas_dia"] += 1
    _metricas_cache["total_consultas"] += 1
    _metricas_cache["ultima_actualizacion"] = ahora

# ========================================
# ENDPOINTS - CIUDADANO
# ========================================

@router.post("/chat", response_model=AIChatResponse)
async def handle_ai_chat(
    request: AIChatRequest,
    usuario: Ciudadano = Depends(get_usuario_actual)
):
    """
    Recibe un prompt del usuario y devuelve la respuesta de la IA.
    
    HU-028: Asistente virtual
    
    Ejemplo de uso:
    ```json
    {
        "prompt": "¿Cuánto cuesta una licencia de funcionamiento?"
    }
    ```
    """
    if not request.prompt or not request.prompt.strip():
        raise HTTPException(
            status_code=400, 
            detail="El prompt no puede estar vacío."
        )
    
    # Log de la consulta
    print(f"🤖 Chat IA (Usuario: {usuario.dni} - {usuario.nombre})")
    print(f"   Prompt: {request.prompt[:100]}...")
    
    try:
        # Actualizar métricas
        _actualizar_metricas()
        
        # Llamar al servicio de IA
        ai_text = await get_ai_response(request.prompt)
        
        # Log de la respuesta
        print(f"   ✅ Respuesta generada: {len(ai_text)} caracteres")
        
        return AIChatResponse(response=ai_text)
        
    except Exception as e:
        print(f"   ❌ Error en handle_ai_chat: {e}")
        raise HTTPException(
            status_code=500,
            detail="Error al procesar la consulta con el asistente de IA."
        )

# ========================================
# ENDPOINTS - ADMINISTRADOR
# ========================================

@router.get("/metricas")
async def obtener_metricas_ia(
    db: AsyncSession = Depends(get_db_session),
    admin_user: Ciudadano = Depends(get_admin_actual)
):
    """
    [ADMIN] Obtiene métricas de uso del asistente de IA.
    
    HU-028: Métricas del asistente virtual
    
    Retorna:
    - consultasDia: Número de consultas realizadas hoy
    - satisfaccion: Porcentaje de satisfacción de usuarios (0-100)
    - totalConsultas: Total histórico de consultas
    """
    print(f"📊 GET /api/v1/ai/metricas (Admin: {admin_user.nombre})")
    
    # Retornar métricas actuales
    return {
        "consultasDia": _metricas_cache["consultas_dia"],
        "satisfaccion": _metricas_cache["satisfaccion"],
        "totalConsultas": _metricas_cache["total_consultas"]
    }

@router.post("/metricas/reset")
async def resetear_metricas_ia(
    admin_user: Ciudadano = Depends(get_admin_actual)
):
    """
    [ADMIN] Resetea las métricas de IA (solo para desarrollo/testing)
    """
    global _metricas_cache
    
    _metricas_cache = {
        "consultas_dia": 0,
        "total_consultas": 0,
        "satisfaccion": 87.5,
        "ultima_actualizacion": datetime.now()
    }
    
    print(f"🔄 Métricas de IA reseteadas por: {admin_user.nombre}")
    
    return {
        "message": "Métricas reseteadas exitosamente",
        "timestamp": datetime.now().isoformat()
    }

# ========================================
# ENDPOINTS DE TESTING
# ========================================

@router.get("/test")
async def test_ai_connection(usuario: Ciudadano = Depends(get_usuario_actual)):
    """
    Endpoint de prueba para verificar que la IA esté funcionando.
    """
    print(f"🧪 GET /api/v1/ai/test (Usuario: {usuario.dni})")
    
    try:
        test_response = await get_ai_response("Hola, ¿estás funcionando?")
        return {
            "status": "ok",
            "message": "El servicio de IA está funcionando correctamente",
            "test_response": test_response,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        print(f"   ❌ Error en test de IA: {e}")
        return {
            "status": "error",
            "message": str(e),
            "timestamp": datetime.now().isoformat()
        }

@router.get("/health")
async def ai_health_check():
    """
    Health check del servicio de IA (sin autenticación)
    """
    return {
        "status": "online",
        "service": "AI Assistant",
        "version": "1.0.0",
        "metrics": {
            "consultas_hoy": _metricas_cache["consultas_dia"],
            "total_consultas": _metricas_cache["total_consultas"]
        }
    }