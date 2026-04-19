# /// script
# dependencies = [
#   "google-genai",
#   "python-dotenv",
# ]
# ///

import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

def list_available_models():
    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    
    print("Modelos disponibles para tu API Key:")
    models = list(client.models.list())
    for model in models[:30]:
        print(f"- {model.name}")

if __name__ == "__main__":
    list_available_models()
