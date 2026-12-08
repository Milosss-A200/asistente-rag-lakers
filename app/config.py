"""Configuración leída de variables de entorno (archivo .env)."""

import os
from hashlib import sha256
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
GEN_MODEL = os.getenv("GEN_MODEL", "gemini-3.6-flash")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "").strip()
LOCAL_GEN_MODEL = os.getenv("LOCAL_GEN_MODEL", "").strip()
LOCAL_GEN_PORT = _int("LOCAL_GEN_PORT", 8089)
_LOCAL_MODELS = {
    "Qwen3-1.7B-MLX-4bit": BASE_DIR / "chroma/models/qwen3-1.7b-mlx-4bit",
    "Qwen3-4B-MLX-4bit": BASE_DIR / "chroma/models/qwen3-4b-mlx-4bit",
}
LOCAL_MODEL_DIRECTORIES = {
    name: path for name, path in _LOCAL_MODELS.items() if (path / "model.safetensors").is_file()
}
if LOCAL_GEN_MODEL:
    GEN_PROVIDER = "local"
    ACTIVE_GEN_MODEL = LOCAL_GEN_MODEL
elif OPENROUTER_MODEL:
    GEN_PROVIDER = "openrouter"
    ACTIVE_GEN_MODEL = OPENROUTER_MODEL
else:
    GEN_PROVIDER = "google"
    ACTIVE_GEN_MODEL = GEN_MODEL
OPENROUTER_FALLBACK_MODEL = os.getenv("OPENROUTER_FALLBACK_MODEL", "").strip()
OPENROUTER_EMBED_MODEL = os.getenv("OPENROUTER_EMBED_MODEL", "").strip()
LOCAL_EMBED_MODEL_DIR = os.getenv("LOCAL_EMBED_MODEL_DIR", "").strip()
LOCAL_EMBED_MODEL = "multilingual-e5-small"
EMBED_PROVIDER = "google"
ACTIVE_EMBED_MODEL = EMBED_MODEL
if LOCAL_EMBED_MODEL_DIR:
    EMBED_PROVIDER = "local"
    ACTIVE_EMBED_MODEL = LOCAL_EMBED_MODEL
elif OPENROUTER_EMBED_MODEL:
    EMBED_PROVIDER = "openrouter"
    ACTIVE_EMBED_MODEL = OPENROUTER_EMBED_MODEL


def openrouter_api_key() -> str | None:
    return os.getenv("OPENROUTER_API_KEY", "").strip() or None

# ChromaDB
CHROMA_DIR = BASE_DIR / os.getenv("CHROMA_DIR", "chroma")
COLLECTION = os.getenv("COLLECTION", "jugadores")
if EMBED_PROVIDER != "google":
    # Cada modelo de embeddings tiene su propio índice vectorial.
    suffix = sha256(ACTIVE_EMBED_MODEL.encode()).hexdigest()[:16]
    COLLECTION = f"{COLLECTION}-{EMBED_PROVIDER}-{suffix}"

# Corpus de ejemplo (POST /ingest con rutas solo acepta archivos dentro de esta carpeta)
DATA_DIR = BASE_DIR / "data"

# Troceado (en palabras)
CHUNK_SIZE = _int("CHUNK_SIZE", 300)
CHUNK_OVERLAP = _int("CHUNK_OVERLAP", 60)

# Recuperación
TOP_K = _int("TOP_K", 4)
# Similitud coseno mínima (0..1) del mejor chunk para intentar responder.
MIN_SCORE = _float("MIN_SCORE", 0.60)
if EMBED_PROVIDER == "local":
    MIN_SCORE = _float("LOCAL_EMBED_MIN_SCORE", 0.85)
elif EMBED_PROVIDER == "openrouter":
    MIN_SCORE = _float("OPENROUTER_MIN_SCORE", MIN_SCORE)

# Embeddings por petición a Google AI (lotes pequeños para no chocar con la cuota)
EMBED_BATCH = _int("EMBED_BATCH", 20)

ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf"}
