# /// script
# dependencies = [
#   "google-genai",
#   "portalocker",
#   "python-dotenv",
#   "openai",
#   "pydantic",
# ]
# ///

import json
import os
import re
import time
from ai_engine import AIEngine
from schema import BatchPlanInterpretation

# Configuración
INPUT_FILE = "benchmark_industria.json"
OUTPUT_DIR = "interpretaciones"

def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "", name).replace(" ", "_").lower()

def clean_plan_data(plans):
    """
    Limpia el archivo para enviar solo lo solicitado:
    nombre_plan, terminos_condiciones, beneficios_publicitados
    """
    cleaned = []
    for i, plan in enumerate(plans):
        cleaned.append({
            "id": i,
            "nombre_plan": plan.get("nombre_plan"),
            "terminos_condiciones": plan.get("terminos_condiciones"),
            "beneficios_publicitados": plan.get("beneficios_publicitados")
        })
    return cleaned

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Directorio '{OUTPUT_DIR}' listo.")

    # Cargar datos
    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            all_plans = json.load(f)
    except Exception as e:
        print(f"Error cargando {INPUT_FILE}: {e}")
        return

    # Limpiar datos (solo 3 campos por plan)
    plans_to_process = clean_plan_data(all_plans)
    print(f"Cargados {len(plans_to_process)} planes con 3 campos clave.")

    # Inicializar AI Engine
    ai = AIEngine()

    print(f"Enviando los {len(plans_to_process)} planes en una sola llamada a Gemini (Pydantic validacion)...")

    prompt = f"""
    Eres un consultor senior estratégico de telecomunicaciones. 
    Analiza el siguiente lote de planes de internet. Para cada plan, realiza una interpretación
    ejecutiva orientada a un Director de Producto y un Director de Marketing. 
    
    En el 'resumen_interpretacion', destaca:
    - La propuesta de valor y posicionamiento del plan.
    - Ventajas competitivas y "ganchos" comerciales.
    - Riesgos percibidos en los términos (permanencia, vigencia) desde un punto de vista estratégico.

    LOTE DE PLANES:
    {json.dumps(plans_to_process, indent=2, ensure_ascii=False)}

    INSTRUCCIONES DE SALIDA:
    1. Responde ÚNICAMENTE con un objeto JSON válido.
    2. Solo incluye dos campos por plan: 'nombre_plan' y 'resumen_interpretacion'.
    """

    max_retries = 3
    for attempt in range(max_retries):
        try:
            # Enviamos el modelo Pydantic directamente como esquema
            response, tokens, success = ai.ask(prompt, schema=BatchPlanInterpretation, max_calls=500)
            
            if success and "interpretaciones" in response:
                interpretations = response["interpretaciones"]
                print(f"Exito. Tokens: {tokens}. Generando archivo consolidado...")

                output_file = "interpretaciones_planes.json"
                with open(output_file, "w", encoding="utf-8") as out_f:
                    json.dump(response, out_f, indent=4, ensure_ascii=False)
                
                print(f"\nProceso finalizado con exito. Archivo unico generado: '{output_file}'")
                return # Exito total

        except Exception as e:
            is_503 = "503" in str(e) or "UNAVAILABLE" in str(e).upper()
            if is_503 and attempt < max_retries - 1:
                wait_time = (attempt + 1) * 10
                print(f"Servidor ocupado (503). Reintentando en {wait_time}s... ({attempt+1}/{max_retries})")
                time.sleep(wait_time)
            else:
                print(f"Error critico durante la ejecucion: {e}")
                break

if __name__ == "__main__":
    main()
