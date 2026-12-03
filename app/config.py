"""Configuración leída de variables de entorno (archivo .env)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Carpeta raíz del proyecto: proyecto_final/rag-app/
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


def _float(name: str, default: float) -> float:
    return float(os.getenv(name, default))


def google_api_key() -> str | None:
    """Clave de Google AI Studio. Acepta GOOGLE_API_KEY o GEMINI_API_KEY."""
    return os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or None


# Modelos de Google AI
EMBED_MODEL = os.getenv("EMBED_MODEL", "gemini-embedding-001")
GEN_MODEL = os.getenv("GEN_MODEL", "gemini-4-hydrogen")

# ChromaDB
CHROMA_DIR = BASE_DIR / os.getenv("CHROMA_DIR", "chroma")
COLLECTION = os.getenv("COLLECTION", "jugadores")

# Corpus de ejemplo (POST /ingest con rutas solo acepta archivos dentro de esta carpeta)
DATA_DIR = BASE_DIR / "data"

# Troceado (en palabras)
CHUNK_SIZE = _int("CHUNK_SIZE", 300)
CHUNK_OVERLAP = _int("CHUNK_OVERLAP", 60)

# Recuperación
TOP_K = _int("TOP_K", 4)
# Similitud coseno mínima (0..1) del mejor chunk para intentar responder.
MIN_SCORE = _float("MIN_SCORE", 0.60)

# Embeddings por petición a Google AI (lotes pequeños para no chocar con la cuota)
EMBED_BATCH = _int("EMBED_BATCH", 20)

ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf"}
