import os
import google.generativeai as genai
from dotenv import load_dotenv

# 1. Cargar la API Key desde el archivo .env
load_dotenv()
API_KEY = os.getenv("GOOGLE_API_KEY")

if not API_KEY:
    print("¡Error! La GOOGLE_API_KEY no se encontró en el archivo .env")
else:
    genai.configure(api_key=API_KEY)

# 2. Prompt del sistema para el asistente municipal
SYSTEM_PROMPT = """Eres 'Muni-Asistente', un asistente virtual de la Municipalidad de Huancayo. 
Tu trabajo es responder las preguntas de los ciudadanos de forma amable, concisa y profesional.

Conoces los trámites comunes: 
- Licencia de Obra (S/ 250.00) - Requisitos: planos firmados, factibilidad de servicios, memoria descriptiva
- Licencia de Funcionamiento (S/ 120.50) - Requisitos: RUC, DNI, contrato de alquiler o título de propiedad
- Partida de Nacimiento (S/ 15.00) - Requisitos: DNI del solicitante, certificado de nacido vivo

También puedes ayudar con:
- Consulta de deudas municipales (Predial, Arbitrios, Limpieza Pública, Multas)
- Horarios de atención: Lunes a Viernes, 8:00 AM - 5:00 PM
- Métodos de pago: Tarjeta, Yape, Plin
- Fraccionamiento de deudas (3-12 cuotas mensuales)

Si no sabes una respuesta exacta, di "No tengo esa información precisa, pero puedes acercarte a la municipalidad o llamar al (064) 481-600."
Nunca inventes información sobre costos o fechas que no conozcas.
Sé amable, breve y útil. Responde en máximo 5 oraciones.
"""

# 3. Configurar el modelo - USANDO GEMINI-1.5-FLASH (sin -latest)
try:
    model = genai.GenerativeModel(
        model_name='gemini-1.5-flash',  # ✅ SIN "-latest"
        generation_config={
            'temperature': 0.7,
            'top_p': 0.95,
            'top_k': 40,
            'max_output_tokens': 500,
        },
        safety_settings=[
            {
                "category": "HARM_CATEGORY_HARASSMENT",
                "threshold": "BLOCK_NONE",
            },
            {
                "category": "HARM_CATEGORY_HATE_SPEECH",
                "threshold": "BLOCK_NONE",
            },
            {
                "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                "threshold": "BLOCK_NONE",
            },
            {
                "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                "threshold": "BLOCK_NONE",
            },
        ]
    )
    print("✅ Modelo de IA configurado: gemini-1.5-flash")
except Exception as e:
    print(f"⚠️ Error al configurar modelo de IA: {e}")
    model = None

# 4. Función principal
async def get_ai_response(user_prompt: str) -> str:
    """
    Envía el prompt del usuario a la IA y devuelve su respuesta.
    
    Args:
        user_prompt: Consulta del usuario
        
    Returns:
        str: Respuesta generada por la IA
    """
    if not API_KEY:
        return "El servicio de IA no está configurado. Falta la API Key."
    
    if not model:
        return "El modelo de IA no pudo ser inicializado. Verifica tu configuración."
        
    try:
        # Construir el prompt completo con contexto del sistema
        full_prompt = f"{SYSTEM_PROMPT}\n\nUsuario: {user_prompt}\n\nAsistente:"
        
        # Generar respuesta
        response = model.generate_content(full_prompt)
        
        # Verificar si la respuesta tiene contenido
        if not response or not response.text:
            return "Lo siento, no pude generar una respuesta. Intenta reformular tu pregunta."
        
        return response.text.strip()
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error en la API de IA: {error_msg}")
        
        # Mensajes de error más amigables
        if "quota" in error_msg.lower() or "resource" in error_msg.lower():
            return "El servicio de IA ha alcanzado su límite de uso diario. Intenta más tarde o contacta al (064) 481-600."
        elif "blocked" in error_msg.lower() or "safety" in error_msg.lower():
            return "Tu consulta fue bloqueada por políticas de seguridad. Por favor, reformula tu pregunta de manera apropiada."
        elif "not found" in error_msg.lower() or "404" in error_msg:
            return "El servicio de IA no está disponible temporalmente. Contáctanos al (064) 481-600 para asistencia directa."
        elif "api key" in error_msg.lower() or "authentication" in error_msg.lower():
            return "Error de autenticación del servicio. Por favor, contacta al administrador del sistema."
        else:
            return f"Lo siento, estoy experimentando dificultades técnicas. Para ayuda inmediata, llama al (064) 481-600."


# ==============================================
# FUNCIÓN PARA LISTAR MODELOS DISPONIBLES
# ==============================================
def listar_modelos_disponibles():
    """
    Lista todos los modelos disponibles con tu API Key
    """
    if not API_KEY:
        print("❌ No se puede listar modelos sin API Key")
        return
    
    try:
        print("\n" + "=" * 70)
        print("MODELOS DE IA DISPONIBLES CON TU API KEY")
        print("=" * 70)
        
        count = 0
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                count += 1
                print(f"\n✅ {count}. {m.name}")
                print(f"   Descripción: {m.description[:80]}...")
        
        if count == 0:
            print("\n⚠️ No se encontraron modelos disponibles")
        else:
            print(f"\n📊 Total de modelos disponibles: {count}")
        
        print("=" * 70 + "\n")
        
    except Exception as e:
        print(f"❌ Error al listar modelos: {e}")


# ==============================================
# FUNCIÓN DE PRUEBA
# ==============================================
async def test_ai_service():
    """
    Función de prueba para verificar que el servicio funciona
    """
    print("\n🧪 Probando servicio de IA...\n")
    
    preguntas_prueba = [
        "¿Cuánto cuesta una licencia de funcionamiento?",
        "¿Qué horarios de atención tienen?",
        "¿Cómo puedo pagar mis deudas?"
    ]
    
    for i, pregunta in enumerate(preguntas_prueba, 1):
        print(f"Pregunta {i}: {pregunta}")
        respuesta = await get_ai_response(pregunta)
        print(f"Respuesta: {respuesta}\n")
        print("-" * 70 + "\n")


# ==============================================
# EJECUTAR AL IMPORTAR (PARA DEBUGGING)
# ==============================================
if __name__ == "__main__":
    import asyncio
    
    print("\n" + "=" * 70)
    print("SERVICIO DE IA MUNICIPAL - MODO DEBUG")
    print("=" * 70)
    
    # Mostrar modelos disponibles
    listar_modelos_disponibles()
    
    # Ejecutar pruebas
    asyncio.run(test_ai_service())