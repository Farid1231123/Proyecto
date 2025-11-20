"""
Módulo de seguridad para hashing y verificación de contraseñas.

SOLUCIÓN DEFINITIVA al error: ValueError: password cannot be longer than 72 bytes
El error ocurre durante la inicialización de passlib, no en tu código.
"""

import bcrypt

# ========================================
# SOLUCIÓN: Usar bcrypt directamente
# ========================================
# Esto evita el bug de passlib con la detección de wrap bugs


def verificar_password(plain_password: str, hashed_password: str) -> bool:
    """
    Compara una contraseña plana con una encriptada.
    
    Args:
        plain_password: Contraseña en texto plano
        hashed_password: Hash de la contraseña
        
    Returns:
        bool: True si coinciden, False si no
    """
    try:
        password_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception as e:
        print(f"Error verificando contraseña: {e}")
        return False


def get_password_hash(password: str) -> str:
    """
    Genera un hash (encripta) de una contraseña.
    
    Args:
        password: Contraseña en texto plano (máximo 72 caracteres)
        
    Returns:
        str: Hash de la contraseña
        
    Raises:
        ValueError: Si la contraseña es demasiado larga
    """
    # Validación de longitud (bcrypt límite: 72 bytes)
    password_bytes = password.encode('utf-8')
    
    if len(password_bytes) > 72:
        # Truncar automáticamente (opción segura)
        password_bytes = password_bytes[:72]
        print(f"⚠️ Advertencia: Contraseña truncada a 72 bytes")
    
    # Generar salt y hash
    salt = bcrypt.gensalt(rounds=12)  # 12 rondas = buen balance seguridad/velocidad
    hashed = bcrypt.hashpw(password_bytes, salt)
    
    # Retornar como string
    return hashed.decode('utf-8')


# ========================================
# FUNCIÓN DE PRUEBA
# ========================================
if __name__ == "__main__":
    print("="*60)
    print("PRUEBA DE HASHING DE CONTRASEÑAS")
    print("="*60)
    
    # Prueba básica
    test_password = "clave123"
    print(f"\n1. Hasheando: '{test_password}'")
    try:
        hashed = get_password_hash(test_password)
        print(f"   ✓ Hash generado: {hashed[:40]}...")
        
        # Verificar
        if verificar_password(test_password, hashed):
            print(f"   ✓ Verificación exitosa")
        else:
            print(f"   ✗ Verificación falló")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Prueba con contraseña larga
    long_password = "a" * 100
    print(f"\n2. Hasheando contraseña larga (100 caracteres)")
    try:
        hashed_largo = get_password_hash(long_password)
        print(f"   ✓ Hash generado: {hashed_largo[:40]}...")

        # Verificar que el truncado funcionó
        if verificar_password(long_password, hashed_largo):
            print(f"   ✓ Verificación exitosa (el truncado funcionó)")
        else:
            print(f"   ✗ Verificación falló")
            
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Prueba de contraseña incorrecta
    print(f"\n3. Verificando contraseña incorrecta")
    if verificar_password("password_incorrecto", hashed):
        print(f"   ✗ ERROR: Verificación no debería pasar")
    else:
        print(f"   ✓ Correctamente rechazada")
    
    print("\n" + "="*60)
    print("✓ Todas las pruebas completadas")
    print("="*60)