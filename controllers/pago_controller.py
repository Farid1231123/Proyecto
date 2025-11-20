from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import List
from decimal import Decimal

from database import get_db_session
from auth import get_usuario_actual
from models import (
    Tramite, Deuda, Pago, Ciudadano, 
    EstadoTramiteEnum, EstadoDeudaEnum, EstadoPagoEnum
)
from schemas import PagoRequest, PagoResponse
from services.simulador_pago import simular_pago_pasarela
from services import pdf_service

router = APIRouter(
    prefix="/api/v1/pagos",
    tags=["Pagos"],
    dependencies=[Depends(get_usuario_actual)]
)

@router.post("/tramite/{tramite_id}", response_model=PagoResponse)
async def pagar_tramite_nuevo(
    tramite_id: int,
    pago_request: PagoRequest,
    db: AsyncSession = Depends(get_db_session),
    usuario: Ciudadano = Depends(get_usuario_actual)
):
    """
    Procesa el pago de un trámite recién creado.
    HU-006: Pago seguro en línea
    """
    print(f"💳 POST /api/v1/pagos/tramite/{tramite_id}")
    print(f"   Usuario: {usuario.nombre} (DNI: {usuario.dni})")
    print(f"   Monto recibido: S/ {pago_request.monto}")
    
    # 1. Buscar el trámite
    query = select(Tramite).where(Tramite.id == tramite_id)
    result = await db.execute(query)
    tramite = result.scalar_one_or_none()

    if not tramite:
        raise HTTPException(status_code=404, detail="Trámite no encontrado.")
    
    # 2. Validar propiedad
    if tramite.ciudadano_id != usuario.id:
        raise HTTPException(status_code=403, detail="No autorizado para pagar este trámite.")

    # 3. Validar monto (CONVERTIR A DECIMAL PARA COMPARAR)
    monto_tramite = Decimal(str(tramite.costo_total))
    monto_pago = Decimal(str(pago_request.monto))
    
    print(f"   Monto del trámite: S/ {monto_tramite}")
    print(f"   Comparación: {monto_pago} == {monto_tramite}? {monto_pago == monto_tramite}")
    
    if monto_pago != monto_tramite:
        raise HTTPException(
            status_code=400, 
            detail=f"El monto del pago (S/ {monto_pago}) no coincide con el costo del trámite (S/ {monto_tramite})."
        )

    # 4. Simular pago
    print(f"   Simulando pago de S/ {monto_pago} con {pago_request.metodo.value}...")
    pago_exitoso = await simular_pago_pasarela(float(monto_pago))
    
    if not pago_exitoso:
        raise HTTPException(status_code=503, detail="La pasarela de pago rechazó la transacción.")

    # 5. Actualizar estado del trámite
    tramite.estado = EstadoTramiteEnum.EN_EVALUACION
    
    # 6. Crear el registro de Pago
    nuevo_pago = Pago(
        monto=monto_pago,
        metodo=pago_request.metodo,
        estado=EstadoPagoEnum.COMPLETADO,
        tramite_id=tramite.id
    )
    db.add(nuevo_pago)
    await db.commit()
    await db.refresh(nuevo_pago)
    
    print(f"   ✓ Pago #{nuevo_pago.id} completado exitosamente")
    
    return PagoResponse(
        id=nuevo_pago.id,
        estado=nuevo_pago.estado,
        monto=nuevo_pago.monto,
        metodo=nuevo_pago.metodo,
        mensaje="Pago procesado exitosamente.",
        tramite_expediente=tramite.expediente
    )

@router.post("/deuda/{deuda_id}", response_model=PagoResponse)
async def pagar_deuda_existente(
    deuda_id: int,
    pago_request: PagoRequest,
    db: AsyncSession = Depends(get_db_session),
    usuario: Ciudadano = Depends(get_usuario_actual)
):
    """
    Procesa el pago de una deuda existente (predial, arbitrios, etc.)
    HU-008: Consulta de deudas pendientes
    """
    print(f"💳 POST /api/v1/pagos/deuda/{deuda_id}")
    print(f"   Usuario: {usuario.nombre} (DNI: {usuario.dni})")
    print(f"   Monto recibido: S/ {pago_request.monto}")
    
    # 1. Buscar la deuda
    query = select(Deuda).where(Deuda.id == deuda_id)
    result = await db.execute(query)
    deuda = result.scalar_one_or_none()

    if not deuda:
        raise HTTPException(status_code=404, detail="Deuda no encontrada.")
        
    # 2. Validar propiedad
    if deuda.ciudadano_id != usuario.id:
        raise HTTPException(status_code=403, detail="No autorizado para pagar esta deuda.")

    # 3. Validar monto (CONVERTIR A DECIMAL PARA COMPARAR)
    monto_deuda = Decimal(str(deuda.monto_total))
    monto_pago = Decimal(str(pago_request.monto))
    
    print(f"   Monto de la deuda: S/ {monto_deuda}")
    print(f"   Comparación: {monto_pago} == {monto_deuda}? {monto_pago == monto_deuda}")
    
    # ✅ PERMITIR DIFERENCIAS PEQUEÑAS POR REDONDEO (0.01)
    diferencia = abs(monto_pago - monto_deuda)
    if diferencia > Decimal("0.01"):
        raise HTTPException(
            status_code=400, 
            detail=f"El monto a pagar (S/ {monto_pago}) no coincide con el total de la deuda (S/ {monto_deuda})."
        )

    # 4. Simular pago
    print(f"   Simulando pago de S/ {monto_pago} con {pago_request.metodo.value}...")
    pago_exitoso = await simular_pago_pasarela(float(monto_pago))
    
    if not pago_exitoso:
        raise HTTPException(status_code=503, detail="La pasarela de pago rechazó la transacción.")
        
    # 5. Actualizar estado de la deuda
    deuda.estado = EstadoDeudaEnum.PAGADO
    
    # 6. Crear el registro de Pago
    nuevo_pago = Pago(
        monto=monto_pago,
        metodo=pago_request.metodo,
        estado=EstadoPagoEnum.COMPLETADO,
        deuda_id=deuda.id
    )
    db.add(nuevo_pago)
    await db.commit()
    await db.refresh(nuevo_pago)
    
    print(f"   ✓ Pago #{nuevo_pago.id} completado exitosamente")

    return PagoResponse(
        id=nuevo_pago.id,
        estado=nuevo_pago.estado,
        monto=nuevo_pago.monto,
        metodo=nuevo_pago.metodo,
        mensaje="El pago de su deuda se procesó correctamente.",
        deuda_id=deuda.id
    )

@router.get("/comprobante/{pago_id}", response_class=Response)
async def descargar_comprobante_pdf(
    pago_id: int,
    db: AsyncSession = Depends(get_db_session),
    usuario: Ciudadano = Depends(get_usuario_actual)
):
    """
    Genera y devuelve un comprobante de pago en PDF.
    HU-007: Generación de comprobantes digitales
    """
    print(f"📄 GET /api/v1/pagos/comprobante/{pago_id}")
    print(f"   Solicitado por: {usuario.nombre} (DNI: {usuario.dni})")
    
    # 1. Buscar el pago en la BD y sus relaciones
    query = (
        select(Pago)
        .options(
            selectinload(Pago.deuda_asociada),
            selectinload(Pago.tramite_asociado)
        )
        .where(Pago.id == pago_id)
    )
    result = await db.execute(query)
    pago = result.scalar_one_or_none()

    # 2. Validaciones de seguridad
    if not pago:
        raise HTTPException(status_code=404, detail="Pago no encontrado.")
    
    # Cargar el item pagado (Deuda o Tramite)
    item_pagado = None
    if pago.deuda_asociada:
        item_pagado = pago.deuda_asociada
    elif pago.tramite_asociado:
        item_pagado = pago.tramite_asociado
    
    if not item_pagado:
        raise HTTPException(status_code=404, detail="No se encontró el item asociado al pago.")
    
    # Validar que el pago le pertenece al usuario (o es admin)
    if item_pagado.ciudadano_id != usuario.id and usuario.role != "admin":
        raise HTTPException(status_code=403, detail="No autorizado para ver este comprobante.")

    # 3. Buscar al ciudadano dueño del item
    query_ciudadano = select(Ciudadano).where(Ciudadano.id == item_pagado.ciudadano_id)
    ciudadano_pagador = (await db.execute(query_ciudadano)).scalar_one()

    # 4. Generar PDF
    print(f"   Generando PDF para pago #{pago.id}...")
    try:
        pdf_buffer = pdf_service.generar_comprobante_pdf(
            pago=pago,
            ciudadano=ciudadano_pagador,
            item_pagado=item_pagado
        )
        
        pdf_bytes = pdf_buffer.getvalue()
        pdf_buffer.close()
        
        print(f"   ✓ PDF generado: {len(pdf_bytes)} bytes")

        # 5. Devolver el archivo PDF
        headers = {
            'Content-Disposition': f'attachment; filename="comprobante_pago_{pago.id}.pdf"'
        }
        return Response(content=pdf_bytes, media_type='application/pdf', headers=headers)
        
    except Exception as e:
        print(f"   ✗ Error al generar PDF: {e}")
        raise HTTPException(status_code=500, detail=f"Error al generar el comprobante: {str(e)}")