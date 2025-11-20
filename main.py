from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError
import uvicorn
from contextlib import asynccontextmanager
import os

# ===============================================
# IMPORTACIONES DE CONTROLADORES
# ===============================================
from controllers.ciudadano_controller import router as ciudadano_router
from controllers.tramite_controller import router as tramite_router
from controllers.deuda_controller import router as deuda_router
from controllers.pago_controller import router as pago_router
from controllers.auth_controller import router as auth_router
from controllers.admin_controller import router as admin_router
from controllers.ai_controller import router as ai_router
from seed import init_db

import models 

# --- Crear directorios estáticos si no existen ---
STATIC_DIR = "static"
UPLOADS_DIR = os.path.join(STATIC_DIR, "uploads")
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Iniciando aplicación y conectando a la base de datos...")
    await init_db()
    print("✅ Base de datos inicializada correctamente.")
    yield
    print("🛑 Cerrando aplicación...")

app = FastAPI(
    title="Portal Municipal Huancayo - Trámites en Línea",
    description="API para la gestión de trámites y deudas municipales.",
    version="2.0.0",
    lifespan=lifespan
)

# --- Montar archivos estáticos ---
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")
templates = Jinja2Templates(directory="templates")


# ========================================================
# --- INCLUIR TODOS LOS ROUTERS ---
# ========================================================
app.include_router(auth_router)        # Autenticación (debe ir primero)
app.include_router(admin_router)       # Admin
app.include_router(ai_router)          # Asistente IA
app.include_router(ciudadano_router)   # Ciudadanos
app.include_router(tramite_router)     # Trámites
app.include_router(deuda_router)       # Deudas
app.include_router(pago_router)        # Pagos
# ========================================================


# ========================================================
# --- RUTAS ESPECIALES ---
# ========================================================

# Ruta principal para servir el Frontend
@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Página principal del portal municipal"""
    return templates.TemplateResponse("index.html", {"request": request})

# Ruta para el favicon (evitar 404)
@app.get('/favicon.ico', include_in_schema=False)
async def favicon():
    """
    Sirve el favicon del sitio.
    Si no existe, devuelve 204 (No Content) para evitar errores en logs.
    """
    favicon_path = os.path.join(STATIC_DIR, "favicon.ico")
    if os.path.exists(favicon_path):
        return FileResponse(favicon_path)
    # Si no existe, devuelve respuesta vacía sin error
    return JSONResponse(status_code=204, content=None)

# Ruta de health check (útil para monitoreo)
@app.get('/health', include_in_schema=False)
async def health_check():
    """Endpoint para verificar que el servidor está funcionando"""
    return {"status": "ok", "message": "Portal Municipal está en línea"}

# ========================================================
# --- MANEJO DE ERRORES GLOBAL ---
# ========================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Maneja cualquier excepción no capturada"""
    print(f"❌ Error global capturado: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False, 
            "error": "Ha ocurrido un error inesperado en el servidor.",
            "detail": str(exc) if app.debug else None
        }
    )

@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    """Maneja errores de base de datos"""
    print(f"❌ Error de base de datos: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False, 
            "error": "Error al procesar la solicitud en la base de datos."
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Maneja errores de validación de datos de entrada"""
    print(f"⚠️ Error de validación: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False, 
            "error": "Datos de entrada inválidos.", 
            "details": exc.errors()
        }
    )

# ========================================================
# --- MIDDLEWARE (Opcional) ---
# ========================================================

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware para loguear todas las peticiones"""
    # Ignorar logs de archivos estáticos y favicon
    if not request.url.path.startswith(("/static", "/favicon.ico", "/uploads")):
        print(f"📨 {request.method} {request.url.path}")
    
    response = await call_next(request)
    return response

# ========================================================
# --- EJECUTAR LA APLICACIÓN ---
# ========================================================

if __name__ == "__main__":
    uvicorn.run(
        "main:app", 
        host="127.0.0.1", 
        port=8000, 
        reload=True,
        log_level="info"
    )