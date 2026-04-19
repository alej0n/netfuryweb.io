import os
import tomllib
import portalocker
from google import genai
from google.genai import types
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class AIEngine:
    def __init__(self, config_path="config.toml"):
        with open(config_path, "rb") as f:
            self.config = tomllib.load(f)
        
        self.provider = self.config["ai"]["provider"]
        self.model = self.config["ai"]["model"]
        self.image_model = self.config["ai"].get("image_model", self.model)
        self.counter_file = ".usage_counter"
        self._setup()

    def _setup(self):
        if self.provider == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            self.client = genai.Client(api_key=api_key)
        elif self.provider == "ollama":
            self.engine = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

    def _get_atomic_count_and_increment(self, max_calls):
        """
        Lee el contador de un archivo con bloqueo exclusivo (portalocker).
        Si es menor al límite, lo incrementa y devuelve True + nuevo conteo.
        Si ya llegó al límite, devuelve False + conteo actual.
        """
        if not os.path.exists(self.counter_file):
            with open(self.counter_file, "w") as f:
                f.write("0")

        try:
            with open(self.counter_file, "r+") as f:
                # Bloqueo exclusivo del archivo
                portalocker.lock(f, portalocker.LOCK_EX)
                
                content = f.read().strip()
                current_count = int(content) if content else 0
                
                if current_count >= max_calls:
                    portalocker.unlock(f)
                    return False, current_count
                
                new_count = current_count + 1
                f.seek(0)
                f.write(str(new_count))
                f.truncate()
                
                portalocker.unlock(f)
                return True, new_count
        except Exception as e:
            print(f"  [ERROR ATOMIC COUNTER] {e}")
            return False, 999 # Bloqueo por seguridad ante error

    def ask(self, prompt, schema=None, image_data=None, current_calls=0, max_calls=100, model_override=None):
        # 1. VERIFICACIÓN ATÓMICA
        allowed, atomic_count = self._get_atomic_count_and_increment(max_calls)
        
        if not allowed:
            print(f"  [AI ENGINE] BLOQUEO ATÓMICO: Límite de {max_calls} alcanzado (Real: {atomic_count}). Abortando.")
            placeholder = {"module_description": "Límite alcanzado", "relevant_info": "Bloqueo por seguridad atómica", "offers": [], "links": []}
            return (placeholder if schema else "Límite alcanzado"), 0, False # False indica que NO consumió llamada real

        try:
            if self.provider == "gemini":
                config = {}
                if schema:
                    config = {
                        "response_mime_type": "application/json",
                        "response_schema": schema
                    }
                
                contents = [prompt]
                if image_data:
                    # En la nueva SDK google-genai, los bytes deben envolverse en un Part
                    if isinstance(image_data, bytes):
                        contents.append(types.Part.from_bytes(data=image_data, mime_type="image/jpeg"))
                    else:
                        contents.append(image_data)
                
                target_model = model_override if model_override else self.model
                
                response = self.client.models.generate_content(
                    model=target_model,
                    contents=contents,
                    config=config
                )
                
                usage = getattr(response, "usage_metadata", None)
                token_count = int(usage.total_token_count) if usage else 0
                
                import json
                res_text = response.text
                if schema:
                    return json.loads(res_text), token_count, True # True = Ejecutada
                return res_text, token_count, True
            
            elif self.provider == "ollama":
                response = self.engine.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}]
                )
                content = response.choices[0].message.content
                return content, 0, True
                
        except Exception as e:
            # Si hay error, el contador atómico ya sumó 1. 
            # Podríamos restar 1 aquí si quisiéramos ser ultra precisos con reintentos.
            if "404" in str(e) and self.provider == "gemini":
                print(f"\n[ERROR] Modelo no encontrado.")
            raise e

if __name__ == "__main__":
    ai = AIEngine()
    print(f"Probando {ai.provider} con bloqueo atómico...")
    res, tokens = ai.ask("Hola", max_calls=5)
    print(f"Respuesta: {res}")
