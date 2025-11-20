"""
Script simple para resetear la BD sin complicaciones
"""
import asyncio
import os

async def fix_database():
    # Eliminar archivo viejo
    if os.path.exists("municipalidad.db"):
        os.remove("municipalidad.db")
        print("✓ Archivo viejo eliminado")
    
    # Importar modelos y crear tablas
    from database import engine, Base
    from models import Ciudadano, Deuda, Tramite, Pago
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print("✓ Tablas creadas")
    
    # Insertar datos de prueba
    from seed import seed_test_data
    await seed_test_data()
    
    print("\n✅ Base de datos lista para usar!")

if __name__ == "__main__":
    asyncio.run(fix_database())