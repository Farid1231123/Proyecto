from sqlalchemy import select, func
from decimal import Decimal
from datetime import date, timedelta

from database import engine, Base, AsyncSessionLocal

# ========================================
# ⚠️ CRÍTICO: IMPORTAR TODOS LOS MODELOS ANTES DE CREAR TABLAS
# ========================================
# Esto asegura que SQLAlchemy conozca todos los modelos cuando cree las tablas
from models import (
    Ciudadano, 
    Deuda, 
    Tramite, 
    Pago,
    TipoDeudaEnum, 
    EstadoDeudaEnum,
    TipoTramiteEnum,
    EstadoTramiteEnum
)

async def reset_and_seed_db():
    """
    MODO DESARROLLO: Borra y recrea la base de datos con datos de prueba.
    ⚠️ CUIDADO: Elimina todos los datos existentes.
    """
    print("=" * 60)
    print("⚠️  RESETEO COMPLETO DE BASE DE DATOS")
    print("=" * 60)
    
    # Eliminar y recrear todas las tablas
    async with engine.begin() as conn:
        print("⏳ Eliminando tablas existentes...")
        await conn.run_sync(Base.metadata.drop_all)
        print("✓ Tablas eliminadas")
        
        print("⏳ Creando nuevas tablas...")
        await conn.run_sync(Base.metadata.create_all)
        print("✓ Tablas recreadas")
    
    # Sembrar datos de prueba
    await seed_test_data()
    print("=" * 60)


async def init_db():
    """
    MODO SEGURO: Solo crea las tablas si no existen y agrega datos de prueba si es necesario.
    No elimina datos existentes.
    """
    print("=" * 60)
    print("INICIALIZACIÓN DE BASE DE DATOS")
    print("=" * 60)
    
    # Crear tablas solo si no existen
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print("✓ Tablas verificadas/creadas")
    
    # Verificar si ya hay datos
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(func.count(Ciudadano.id)))
        count = result.scalar()
        
        if count > 0:
            print(f"✓ Base de datos ya contiene {count} ciudadano(s)")
            print("  (Usa reset_and_seed_db() para eliminar todo)")
        else:
            print("📝 Base de datos vacía. Insertando datos de prueba...")
            await seed_test_data()
    
    print("=" * 60)


async def seed_test_data():
    """
    Crea datos de prueba en la base de datos.
    """
    # Importar aquí para evitar ciclos de importación
    from security import get_password_hash
    
    print("\n⏳ Insertando datos de prueba...")
    
    async with AsyncSessionLocal() as session:
        try:
            # === CIUDADANO DE PRUEBA ===
            password_hash = get_password_hash("clave123")
            ciudadano_prueba = Ciudadano(
                dni='12345678',
                nombre='JUAN CARLOS DELGADO MARTINEZ',
                email='jcdelgado@gmail.com',
                telefono='987654321',
                direccion='JR. REAL 456, HUANCAYO',
                hashed_password=password_hash,
                role='ciudadano'
            )
            session.add(ciudadano_prueba)
            await session.flush()  # Forzar la inserción para obtener el ID
            print("  ✓ Ciudadano creado: Juan Carlos (DNI: 12345678)")
            
            # === ADMINISTRADOR ===
            admin_hash = get_password_hash("admin123")
            admin_prueba = Ciudadano(
                dni='87654321',
                nombre='ADMINISTRADOR DEL SISTEMA',
                email='admin@munihuancayo.gob.pe',
                telefono='964123456',
                direccion='PLAZA PRINCIPAL S/N, HUANCAYO',
                hashed_password=admin_hash,
                role='admin'
            )
            session.add(admin_prueba)
            await session.flush()
            print("  ✓ Admin creado: Administrador (DNI: 87654321)")
            
            # === DEUDA VENCIDA (Predial) ===
            fecha_vencida = date.today() - timedelta(days=90)
            deuda_vencida = Deuda(
                ciudadano_id=ciudadano_prueba.id,
                tipo=TipoDeudaEnum.PREDIAL,
                monto_base=Decimal("150.00"),
                intereses_moratorios=Decimal("15.00"),
                monto_total=Decimal("165.00"),
                periodo='2024-Q1',
                fecha_vencimiento=fecha_vencida,
                estado=EstadoDeudaEnum.VENCIDO
            )
            session.add(deuda_vencida)
            print("  ✓ Deuda vencida: S/ 165.00 (Predial)")
            
            # === DEUDA PENDIENTE (Limpieza Pública) ===
            fecha_futura = date.today() + timedelta(days=30)
            deuda_futura = Deuda(
                ciudadano_id=ciudadano_prueba.id,
                tipo=TipoDeudaEnum.LIMPIEZA_PUBLICA,
                monto_base=Decimal("80.50"),
                intereses_moratorios=Decimal("0.00"),
                monto_total=Decimal("80.50"),
                periodo='2025-11',
                fecha_vencimiento=fecha_futura,
                estado=EstadoDeudaEnum.PENDIENTE
            )
            session.add(deuda_futura)
            print("  ✓ Deuda pendiente: S/ 80.50 (Limpieza Pública)")
            
            # === DEUDA ARBITRIOS ===
            deuda_arbitrios = Deuda(
                ciudadano_id=ciudadano_prueba.id,
                tipo=TipoDeudaEnum.ARBITRIOS,
                monto_base=Decimal("45.00"),
                intereses_moratorios=Decimal("0.00"),
                monto_total=Decimal("45.00"),
                periodo='2025-10',
                fecha_vencimiento=date.today() + timedelta(days=15),
                estado=EstadoDeudaEnum.PENDIENTE
            )
            session.add(deuda_arbitrios)
            print("  ✓ Deuda pendiente: S/ 45.00 (Arbitrios)")
            
            # Confirmar todos los cambios
            await session.commit()
            print("\n✅ Datos insertados exitosamente")
            
        except Exception as e:
            await session.rollback()
            print(f"\n❌ Error al insertar datos: {e}")
            raise
    
    print("\n📊 RESUMEN DE DATOS DE PRUEBA:")
    print("  👤 Usuarios creados: 2")
    print("     - Ciudadano: DNI 12345678 / Contraseña: clave123")
    print("     - Admin:     DNI 87654321 / Contraseña: admin123")
    print("  💰 Deudas creadas: 3")
    print("     - Total deuda: S/ 290.50")


# === EJECUTAR DIRECTAMENTE ===
if __name__ == "__main__":
    import asyncio
    import sys
    
    print("\n" + "=" * 60)
    print("SCRIPT DE INICIALIZACIÓN DE BASE DE DATOS")
    print("=" * 60)
    print("\nOpciones:")
    print("  1. Modo seguro (crear tablas y datos si no existen)")
    print("  2. Reseteo completo (⚠️  ELIMINA TODOS LOS DATOS)")
    print("=" * 60)
    
    # Puedes cambiar esto según necesites
    modo = input("\nSelecciona modo (1/2) [por defecto: 1]: ").strip() or "1"
    
    if modo == "2":
        confirmar = input("\n⚠️  ¿Estás seguro de ELIMINAR TODOS LOS DATOS? (escribe 'SI'): ")
        if confirmar.upper() == "SI":
            try:
                asyncio.run(reset_and_seed_db())
                print("\n✅ PROCESO COMPLETADO EXITOSAMENTE")
                print("=" * 60)
            except Exception as e:
                print(f"\n❌ ERROR: {e}")
                sys.exit(1)
        else:
            print("❌ Operación cancelada")
    else:
        try:
            asyncio.run(init_db())
            print("\n✅ PROCESO COMPLETADO EXITOSAMENTE")
            print("=" * 60)
        except Exception as e:
            print(f"\n❌ ERROR: {e}")
            sys.exit(1)