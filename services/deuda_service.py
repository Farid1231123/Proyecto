from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from models import Deuda
from typing import List, Tuple

# Tasa de Interés Moratorio (TIM) diaria - Ej: 1.2% mensual / 30 días
TIM_DIARIA = Decimal("0.012") / Decimal("30")

class DeudaService:
    """
    HU-007: Lógica de negocio para el cálculo de intereses.
    """
    
    @staticmethod
    def esta_vencida(fecha_vencimiento: date) -> bool:
        return date.today() > fecha_vencimiento

    @staticmethod
    def calcular_intereses(
        monto_base: Decimal, 
        fecha_vencimiento: date
    ) -> Tuple[Decimal, Decimal, bool]:
        
        hoy = date.today()
        intereses = Decimal("0.00")
        vencida = False
        
        if hoy > fecha_vencimiento:
            vencida = True
            dias_retraso = (hoy - fecha_vencimiento).days
            
            interes_calculado = monto_base * TIM_DIARIA * Decimal(dias_retraso)
            intereses = interes_calculado.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
            
        monto_total = monto_base + intereses
        return intereses, monto_total, vencida

    @staticmethod
    def calcular_total_deudas(
        deudas_municipales: List, # Lista de objetos Deuda (schemas)
        deudas_sunat: List # Lista de objetos DeudaTributaria (schemas)
    ) -> Decimal:
        
        total_muni = sum(d.monto_total for d in deudas_municipales)
        total_sunat = sum(d.monto for d in deudas_sunat)
        return total_muni + total_sunat