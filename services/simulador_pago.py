import asyncio

async def simular_pago_pasarela(monto: float) -> bool:
    """
    Simula una llamada a una pasarela de pagos externa (ej. Stripe, Yape, Plin).
    
    En un proyecto real, aquí iría una llamada HTTP (con 'httpx') a la API
    de la pasarela de pago y esperaría una confirmación.
    
    Para esta simulación, simplemente esperamos 3 segundos y asumimos
    que el pago siempre es exitoso.
    """
    print(f"Contactando a la pasarela de pago... procesando S/ {monto:.2f}")
    
    # Simula el tiempo de espera de la red (3 segundos)
    await asyncio.sleep(3) 
    
    # En esta simulación, el pago siempre es exitoso.
    print("¡Pago aprobado por la pasarela!")
    return True