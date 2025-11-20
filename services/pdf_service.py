"""
Servicio para generar comprobantes de pago en PDF.
HU-007: Generación de comprobantes digitales
"""

import qrcode
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from datetime import datetime
from PIL import Image

# Importaciones de tipos para type hints
from typing import Union
from models import Pago, Ciudadano, Deuda, Tramite

# Constantes de diseño
ANCHO, ALTO = A4
MARGEN_IZQ = 20 * mm
MARGEN_SUP = ALTO - (20 * mm)

# Colores corporativos
COLOR_PRIMARIO = HexColor('#1e3a8a')  # Azul oscuro
COLOR_SECUNDARIO = HexColor('#3b82f6')  # Azul claro
COLOR_EXITO = HexColor('#10b981')  # Verde


def generar_comprobante_pdf(
    pago: Pago, 
    ciudadano: Ciudadano, 
    item_pagado: Union[Deuda, Tramite]
) -> BytesIO:
    """
    Genera un comprobante de pago en PDF con código QR de verificación.
    
    Args:
        pago: Instancia del modelo Pago
        ciudadano: Instancia del modelo Ciudadano que realizó el pago
        item_pagado: Instancia de Deuda o Tramite que fue pagado
    
    Returns:
        BytesIO: Buffer con el contenido del PDF
    
    Cumple con:
        - HU-007: Generación de comprobantes digitales
        - Código QR de verificación
        - Diseño profesional y legible
    """
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    
    # ===========================================
    # 1. CABECERA CON LOGO Y TÍTULO
    # ===========================================
    c.setFillColor(COLOR_PRIMARIO)
    c.rect(0, ALTO - (30 * mm), ANCHO, 30 * mm, fill=True, stroke=False)
    
    c.setFillColor(HexColor('#ffffff'))
    c.setFont("Helvetica-Bold", 20)
    c.drawString(MARGEN_IZQ, MARGEN_SUP - (10 * mm), "COMPROBANTE DE PAGO")
    
    c.setFont("Helvetica", 11)
    c.drawString(MARGEN_IZQ, MARGEN_SUP - (17 * mm), "Municipalidad Provincial de Huancayo")
    c.drawString(MARGEN_IZQ, MARGEN_SUP - (23 * mm), f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    
    # ===========================================
    # 2. NÚMERO DE COMPROBANTE (DESTACADO)
    # ===========================================
    c.setFillColor(COLOR_EXITO)
    c.setFont("Helvetica-Bold", 14)
    numero_comprobante = f"N° {pago.id:08d}"
    c.drawRightString(ANCHO - MARGEN_IZQ, MARGEN_SUP - (10 * mm), numero_comprobante)
    
    # ===========================================
    # 3. DATOS DEL CIUDADANO
    # ===========================================
    y_pos = MARGEN_SUP - (40 * mm)
    
    c.setFillColor(COLOR_PRIMARIO)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(MARGEN_IZQ, y_pos, "DATOS DEL CONTRIBUYENTE")
    
    y_pos -= 7 * mm
    c.setFillColor(HexColor('#000000'))
    c.setFont("Helvetica", 10)
    
    datos_ciudadano = [
        ("Nombre:", ciudadano.nombre),
        ("DNI:", ciudadano.dni),
        ("Dirección:", ciudadano.direccion or "No registrada"),
        ("Email:", ciudadano.email or "No registrado")
    ]
    
    for label, valor in datos_ciudadano:
        c.setFont("Helvetica-Bold", 10)
        c.drawString(MARGEN_IZQ, y_pos, label)
        c.setFont("Helvetica", 10)
        c.drawString(MARGEN_IZQ + (25 * mm), y_pos, valor)
        y_pos -= 5 * mm
    
    # ===========================================
    # 4. DETALLES DE LA TRANSACCIÓN
    # ===========================================
    y_pos -= 5 * mm
    
    c.setFillColor(COLOR_PRIMARIO)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(MARGEN_IZQ, y_pos, "DETALLES DE LA TRANSACCIÓN")
    
    y_pos -= 7 * mm
    c.setFillColor(HexColor('#000000'))
    c.setFont("Helvetica", 10)
    
    # Determinar el tipo de item pagado
    if isinstance(item_pagado, Deuda):
        tipo_item = "Pago de Deuda"
        concepto = f"{item_pagado.tipo.value}"
        referencia = f"Periodo: {item_pagado.periodo}"
    elif isinstance(item_pagado, Tramite):
        tipo_item = "Pago de Trámite"
        concepto = f"{item_pagado.tipo.value}"
        referencia = f"Expediente: {item_pagado.expediente}"
    else:
        tipo_item = "Pago"
        concepto = "Concepto no especificado"
        referencia = "-"
    
    detalles_pago = [
        ("Tipo:", tipo_item),
        ("Concepto:", concepto),
        ("Referencia:", referencia),
        ("Método de Pago:", pago.metodo.value),
        ("Estado:", pago.estado.value),
        ("Fecha de Pago:", pago.fecha_pago.strftime('%d/%m/%Y %H:%M'))
    ]
    
    for label, valor in detalles_pago:
        c.setFont("Helvetica-Bold", 10)
        c.drawString(MARGEN_IZQ, y_pos, label)
        c.setFont("Helvetica", 10)
        c.drawString(MARGEN_IZQ + (35 * mm), y_pos, str(valor))
        y_pos -= 5 * mm
    
    # ===========================================
    # 5. MONTO TOTAL (DESTACADO)
    # ===========================================
    y_pos -= 5 * mm
    
    # Caja de monto
    c.setFillColor(HexColor('#f0f9ff'))
    c.setStrokeColor(COLOR_SECUNDARIO)
    c.setLineWidth(2)
    c.rect(MARGEN_IZQ, y_pos - (15 * mm), 80 * mm, 15 * mm, fill=True, stroke=True)
    
    c.setFillColor(COLOR_PRIMARIO)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(MARGEN_IZQ + (5 * mm), y_pos - (10 * mm), "MONTO TOTAL:")
    
    c.setFillColor(COLOR_EXITO)
    c.setFont("Helvetica-Bold", 18)
    monto_texto = f"S/ {float(pago.monto):.2f}"
    c.drawRightString(MARGEN_IZQ + (75 * mm), y_pos - (10 * mm), monto_texto)
    
    # ===========================================
    # 6. CÓDIGO QR DE VERIFICACIÓN
    # ===========================================
    y_qr = y_pos - (35 * mm)
    
    # Datos para el QR
    qr_data = (
        f"COMPROBANTE MUNICIPAL\n"
        f"ID: {pago.id}\n"
        f"DNI: {ciudadano.dni}\n"
        f"Monto: S/ {float(pago.monto):.2f}\n"
        f"Fecha: {pago.fecha_pago.strftime('%d/%m/%Y')}\n"
        f"Verificar en: munihuancayo.gob.pe/verificar/{pago.id}"
    )
    
    # Generar QR
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    # Convertir a imagen PIL
    qr_img_pil = qr.make_image(fill_color="black", back_color="white")
    
    # Guardar en buffer temporal
    qr_buffer = BytesIO()
    qr_img_pil.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    
    # Crear ImageReader para reportlab
    qr_img_reader = ImageReader(qr_buffer)
    
    # Dibujar QR en el PDF
    qr_size = 35 * mm
    c.drawImage(qr_img_reader, ANCHO - MARGEN_IZQ - qr_size, y_qr, 
                width=qr_size, height=qr_size)
    
    # Texto junto al QR
    c.setFillColor(HexColor('#000000'))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(MARGEN_IZQ, y_qr + (30 * mm), "CÓDIGO DE VERIFICACIÓN")
    c.setFont("Helvetica", 8)
    c.drawString(MARGEN_IZQ, y_qr + (25 * mm), "Escanee este código QR para")
    c.drawString(MARGEN_IZQ, y_qr + (22 * mm), "verificar la autenticidad del pago.")
    
    # ===========================================
    # 7. PIE DE PÁGINA
    # ===========================================
    c.setFillColor(HexColor('#6b7280'))
    c.setFont("Helvetica", 8)
    
    pie_texto = [
        "Este comprobante es válido para fines tributarios y contables.",
        "Conserve este documento para futuras referencias.",
        "Para consultas: mesadeayuda@munihuancayo.gob.pe | Tel: (064) 481-600"
    ]
    
    y_pie = 25 * mm
    for texto in pie_texto:
        c.drawCentredString(ANCHO / 2, y_pie, texto)
        y_pie -= 4 * mm
    
    # Línea decorativa en el pie
    c.setStrokeColor(COLOR_PRIMARIO)
    c.setLineWidth(1)
    c.line(MARGEN_IZQ, 15 * mm, ANCHO - MARGEN_IZQ, 15 * mm)
    
    # ===========================================
    # 8. FINALIZAR Y RETORNAR
    # ===========================================
    c.showPage()
    c.save()
    
    # Cerrar buffer del QR
    qr_buffer.close()
    
    # Rebobinar buffer principal
    buffer.seek(0)
    
    return buffer


# ===========================================
# FUNCIÓN DE PRUEBA (OPCIONAL)
# ===========================================
if __name__ == "__main__":
    """
    Prueba local del generador de PDF.
    Crear objetos mock para testing.
    """
    from decimal import Decimal
    from datetime import datetime
    
    # Mock de objetos
    class MockCiudadano:
        nombre = "JUAN CARLOS DELGADO MARTINEZ"
        dni = "12345678"
        direccion = "JR. REAL 456, HUANCAYO"
        email = "jcdelgado@gmail.com"
    
    class MockPago:
        id = 12345
        monto = Decimal("250.00")
        metodo = type('obj', (object,), {'value': 'TARJETA'})
        estado = type('obj', (object,), {'value': 'COMPLETADO'})
        fecha_pago = datetime.now()
    
    class MockTramite:
        tipo = type('obj', (object,), {'value': 'Licencia de Obra'})
        expediente = "LOB-00123"
    
    # Generar PDF de prueba
    ciudadano = MockCiudadano()
    pago = MockPago()
    tramite = MockTramite()
    
    pdf_buffer = generar_comprobante_pdf(pago, ciudadano, tramite)
    
    # Guardar en archivo
    with open("comprobante_prueba.pdf", "wb") as f:
        f.write(pdf_buffer.getvalue())
    
    print("✓ PDF de prueba generado: comprobante_prueba.pdf")