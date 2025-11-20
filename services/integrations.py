import asyncio
from schemas import CiudadanoReniec, CiudadanoBase, DeudaTributaria
from typing import List
from decimal import Decimal

class IntegracionReniec:
    """
    HU-014: Simulación de validación de identidad con RENIEC.
    """
    @staticmethod
    async def validar_dni(dni: str) -> CiudadanoReniec:
        await asyncio.sleep(1.5) # Simular demora de red
        
        if dni == "12345678":
            return CiudadanoReniec(
                success=True,
                data=CiudadanoBase(
                    nombre='JUAN CARLOS DELGADO MARTINEZ',
                    dni=dni,
                    direccion='JR. REAL 456, HUANCAYO'
                )
            )
        else:
             return CiudadanoReniec(success=False)

class IntegracionSunat:
    """
    HU-015: Simulación de consulta tributaria SUNAT.
    """
    @staticmethod
    async def consultar_deudas(dni: str) -> List[DeudaTributaria]:
        await asyncio.sleep(1) # Simular demora de red
        
        # Simular que este DNI tiene una deuda en SUNAT
        if dni == "12345678":
            return [
                DeudaTributaria(
                    descripcion="Impuesto a la Renta 4ta Categoría",
                    monto= Decimal("150.70"),
                    periodo="2024-10"
                )
            ]
        # Por defecto no retorna deudas
        return []