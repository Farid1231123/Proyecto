from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from database import get_db_session
from models import Deuda, Ciudadano
from decimal import Decimal
from schemas import (
    ConsultaDeudaRequest, ConsultaDeudaResponse, 
    PlanPagosRequest, Deuda as DeudaSchema
)
from services.integrations import IntegracionSunat
from services.deuda_service import DeudaService

router = APIRouter(
    prefix="/api/v1/deudas",
    tags=["Deudas"]
)

@router.post("/consultar", response_model=ConsultaDeudaResponse)
async def consultar_deudas(
    req: ConsultaDeudaRequest, 
    db: AsyncSession = Depends(get_db_session)
):
    """
    HU-008: Consultar estado de cuenta (Municipal y SUNAT).
    """
    
    # 1. Buscar al ciudadano
    query_ciudadano = select(Ciudadano).where(Ciudadano.dni == req.dni)
    result_ciudadano = await db.execute(
        query_ciudadano.options(selectinload(Ciudadano.deudas))
    )
    ciudadano_db = result_ciudadano.scalar_one_or_none()
    
    if not ciudadano_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ciudadano no encontrado."
        )
        
    # 2. Consultar deudas de SUNAT (servicio externo)
    deudas_sunat = await IntegracionSunat.consultar_deudas(req.dni)
    
    # 3. Procesar deudas municipales (de la BD) y calcular intereses
    deudas_municipales_resp = []
    for deuda_db in ciudadano_db.deudas:
        # HU-007: Calcular intereses moratorios en tiempo real
        intereses, monto_total, vencida = DeudaService.calcular_intereses(
            deuda_db.monto_base,
            deuda_db.fecha_vencimiento
        )
        
        # Crear el schema de respuesta con ciudadano_id
        deuda_resp = DeudaSchema(
            id=deuda_db.id,
            tipo=deuda_db.tipo,
            monto_base=deuda_db.monto_base,
            periodo=deuda_db.periodo,
            fecha_vencimiento=deuda_db.fecha_vencimiento,
            intereses_moratorios=intereses,
            monto_total=monto_total,
            esta_vencida=vencida,
            estado=deuda_db.estado,
            ciudadano_id=deuda_db.ciudadano_id
        )
        deudas_municipales_resp.append(deuda_resp)

    # 4. Calcular total general
    total_general = DeudaService.calcular_total_deudas(
        deudas_municipales_resp,
        deudas_sunat
    )
    
    return ConsultaDeudaResponse(
        deudasMunicipales=deudas_municipales_resp,
        deudasTributarias=deudas_sunat,
        totalGeneral=total_general
    )

@router.post("/{deuda_id}/fraccionar", status_code=status.HTTP_201_CREATED)
async def crear_plan_pagos(
    deuda_id: int,
    req: PlanPagosRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    HU-009: Crear un plan de pagos fraccionado.
    """
    if not (3 <= req.numero_cuotas <= 12):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El número de cuotas debe estar entre 3 y 12."
        )

    # 1. Buscar la deuda
    query_deuda = select(Deuda).where(Deuda.id == deuda_id)
    result_deuda = await db.execute(query_deuda)
    deuda_db = result_deuda.scalar_one_or_none()

    if not deuda_db:
        raise HTTPException(status_code=404, detail="Deuda no encontrada")
    
    if deuda_db.estado != "PENDIENTE":
        raise HTTPException(status_code=400, detail="La deuda no está pendiente de pago.")

    # (Lógica para crear PlanPagos y VencimientoCuota iría aquí)
    # ...
    
    # 2. Actualizar estado de la deuda
    deuda_db.estado = "FRACCIONADO"
    db.add(deuda_db)
    
    # await db.commit() (get_db_session lo maneja)
    
    return {"message": "Plan de pagos creado exitosamente", "deuda_id": deuda_id}