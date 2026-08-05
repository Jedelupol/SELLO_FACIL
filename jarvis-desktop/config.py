"""
Configuración centralizada de JARVIS Desktop.
Manejo de variables de entorno con python-dotenv.
"""

import os
from dotenv import load_dotenv

# Cargar variables desde .env
load_dotenv()

# API Key de Google Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Nombre del modelo a utilizar
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.5-flash")

# Palabras de activación (wake words)
WAKE_WORDS = [w.strip().lower() for w in os.getenv("WAKE_WORDS", "gemini,ali").split(",")]

# Umbral de energía para VAD (Voice Activity Detection)
VAD_THRESHOLD = int(os.getenv("VAD_THRESHOLD", "150"))

# Ruta de descargas del usuario (Windows)
DOWNLOADS_PATH = os.path.join(os.path.expanduser("~"), "Downloads")

# Directorio base del proyecto
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
