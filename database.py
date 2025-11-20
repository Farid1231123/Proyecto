from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from typing import AsyncGenerator

# --- 1. Definición de la Base ---
Base = declarative_base()

# --- 2. Configuración del Motor ---
DATABASE_URL = "sqlite+aiosqlite:///./municipalidad.db"

# echo=True muestra todas las consultas SQL (útil para desarrollo)
# echo=False para producción (mejor rendimiento)
engine = create_async_engine(
    DATABASE_URL, 
    echo=True,
    future=True  # Usa la API 2.0 de SQLAlchemy
)

# Usar async_sessionmaker (versión moderna recomendada)
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False  # Control manual de flush para mejor rendimiento
)

# --- 3. Función de Sesión (Dependencia) ---
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Proveedor de sesión de base de datos para dependencias de FastAPI.
    
    Uso en endpoints:
        @app.get("/algo")
        async def mi_endpoint(db: AsyncSession = Depends(get_db_session)):
            # usar db aquí
            pass
    
    Yields:
        AsyncSession: Sesión de base de datos activa
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            # El commit solo ocurre si no hay excepciones
            await session.commit()
        except Exception as e:
            # Rollback automático en caso de error
            await session.rollback()
            raise
        finally:
            # El cierre es manejado automáticamente por async with
            await session.close()


# --- 4. Funciones de Utilidad ---
async def init_models():
    """
    Crea todas las tablas en la base de datos.
    Usar solo en desarrollo o primera inicialización.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ Tablas de base de datos creadas")


async def drop_all_tables():
    """
    ⚠️ PELIGRO: Elimina TODAS las tablas de la base de datos.
    Usar solo en desarrollo para resetear la BD.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    print("⚠️ Todas las tablas han sido eliminadas")


async def reset_database():
    """
    Resetea completamente la base de datos (DROP + CREATE).
    Útil para testing y desarrollo.
    """
    await drop_all_tables()
    await init_models()
    print("✓ Base de datos reseteada")