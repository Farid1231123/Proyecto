"""
Script definitivo para inicializar la base de datos correctamente
"""
import asyncio
import os
from decimal import Decimal
from datetime import date, timedelta

async def main():
    print("\n" + "=" * 70)
    print("🔄 INICIALIZACIÓN COMPLETA DE BASE DE DATOS")
    print("=" * 70)
    
    # 1. Eliminar archivo existente
    db_file = "municipalidad.db"
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
            print(f"✓ Archivo '{db_file}' eliminado")
        except Exception as e:
            print(f"❌ Error al eliminar '{db_file}': {e}")
            print("   → Asegúrate de que el servidor FastAPI esté DETENIDO")
            return
    
    # 2. Importar todo lo necesario
    print("\n⏳ Importando modelos...")
    from database import engine, Base, AsyncSessionLocal
    from models import (
        Ciudadano, Deuda, Tramite, Pago,
        TipoDeudaEnum, EstadoDeudaEnum
    )
    from security import get_password_hash
    
    # 3. Crear tablas
    print("⏳ Creando estructura de base de datos...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ Tablas creadas correctamente")
    
    # 4. Pequeña pausa para asegurar que todo se escribió
    import time
    time.sleep(0.5)
    print("✓ Base de datos sincronizada")
    
    # 5. Insertar datos de prueba
    print("\n⏳ Insertando datos de prueba...")
    
    async with AsyncSessionLocal() as session:
        try:
            # Ciudadano de prueba
            password_hash = get_password_hash("clave123")
            ciudadano = Ciudadano(
                dni='12345678',
                nombre='JUAN CARLOS DELGADO MARTINEZ',
                email='jcdelgado@gmail.com',
                telefono='987654321',
                direccion='JR. REAL 456, HUANCAYO',
                hashed_password=password_hash,
                role='ciudadano'
            )
            session.add(ciudadano)
            await session.flush()
            print("  ✓ Ciudadano: Juan Carlos (DNI: 12345678)")
            
            # Administrador
            admin_hash = get_password_hash("admin123")
            admin = Ciudadano(
                dni='87654321',
                nombre='ADMINISTRADOR DEL SISTEMA',
                email='admin@munihuancayo.gob.pe',
                telefono='964123456',
                direccion='PLAZA PRINCIPAL S/N, HUANCAYO',
                hashed_password=admin_hash,
                role='admin'
            )
            session.add(admin)
            await session.flush()
            print("  ✓ Admin: Administrador (DNI: 87654321)")
            
            # Deuda vencida
            fecha_vencida = date.today() - timedelta(days=90)
            deuda1 = Deuda(
                ciudadano_id=ciudadano.id,
                tipo=TipoDeudaEnum.PREDIAL,
                monto_base=Decimal("150.00"),
                intereses_moratorios=Decimal("15.00"),
                monto_total=Decimal("165.00"),
                periodo='2024-Q1',
                fecha_vencimiento=fecha_vencida,
                estado=EstadoDeudaEnum.VENCIDO
            )
            session.add(deuda1)
            print("  ✓ Deuda: S/ 165.00 (Predial - Vencida)")
            
            # Deuda pendiente 1
            fecha_futura = date.today() + timedelta(days=30)
            deuda2 = Deuda(
                ciudadano_id=ciudadano.id,
                tipo=TipoDeudaEnum.LIMPIEZA_PUBLICA,
                monto_base=Decimal("80.50"),
                intereses_moratorios=Decimal("0.00"),
                monto_total=Decimal("80.50"),
                periodo='2025-11',
                fecha_vencimiento=fecha_futura,
                estado=EstadoDeudaEnum.PENDIENTE
            )
            session.add(deuda2)
            print("  ✓ Deuda: S/ 80.50 (Limpieza Pública)")
            
            # Deuda pendiente 2
            deuda3 = Deuda(
                ciudadano_id=ciudadano.id,
                tipo=TipoDeudaEnum.ARBITRIOS,
                monto_base=Decimal("45.00"),
                intereses_moratorios=Decimal("0.00"),
                monto_total=Decimal("45.00"),
                periodo='2025-10',
                fecha_vencimiento=date.today() + timedelta(days=15),
                estado=EstadoDeudaEnum.PENDIENTE
            )
            session.add(deuda3)
            print("  ✓ Deuda: S/ 45.00 (Arbitrios)")
            
            # Confirmar todo
            await session.commit()
            
            print("\n✅ Datos insertados exitosamente")
            
        except Exception as e:
            await session.rollback()
            print(f"\n❌ Error al insertar datos: {e}")
            import traceback
            traceback.print_exc()
            return
    
    # 6. Verificar datos insertados
    print("\n⏳ Verificando datos insertados...")
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select, func
        
        # Contar ciudadanos
        result = await session.execute(select(func.count(Ciudadano.id)))
        count_ciudadanos = result.scalar()
        
        # Contar deudas
        result = await session.execute(select(func.count(Deuda.id)))
        count_deudas = result.scalar()
        
        print(f"✓ Ciudadanos en BD: {count_ciudadanos}")
        print(f"✓ Deudas en BD: {count_deudas}")
    
    # 7. Resumen final
    print("\n" + "=" * 70)
    print("✅ BASE DE DATOS LISTA PARA USAR")
    print("=" * 70)
    print("\n📋 CREDENCIALES DE PRUEBA:")
    print("   👤 Ciudadano:")
    print("      DNI: 12345678")
    print("      Contraseña: clave123")
    print("\n   👨‍💼 Administrador:")
    print("      DNI: 87654321")
    print("      Contraseña: admin123")
    print("\n💰 Deudas de Prueba: 3 (Total: S/ 290.50)")
    print("\n🚀 Puedes iniciar el servidor con: python main.py")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Operación cancelada por el usuario")
    except Exception as e:
        print(f"\n\n❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()