"""API FastAPI del sistema RAG: /health, /ingest, /query.

Arranque (desde proyecto_final/rag-app):
    uvicorn app.main:app --reload --port 8000
Documentación interactiva: http://localhost:8000/docs
"""

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from google.genai import errors as genai_errors
from pydantic import BaseModel, Field

from . import config, openrouter, store, team_facts
from .chunk import chunk_document
from .embed import MissingAPIKey, embed_documents, embed_query
from .generate import (
    ABSTAIN_LOW_SCORE,
    DEFAULT_PROMPT,
    FULL_DEFAULT_PROMPT,
    LocalGenerationError,
    MAX_FULL_PROMPT_CHARS,
    MAX_PROMPT_CHARS,
    SYSTEM,
    answer,
)

app = FastAPI(
    title="Asistente de Los Angeles Lakers",
    description="Pregunta por los Lakers, sus jugadores, su historia, sus resultados y sus movimientos de plantilla.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Modelos de entrada / salida ----------


class QueryIn(BaseModel):
    question: str = Field(..., examples=["¿En qué posición juega el capitán?"])
    top_k: int | None = Field(None, ge=1, le=10, description=f"Chunks a recuperar (por defecto {config.TOP_K})")
    source: str | None = Field(None, description="Opcional: buscar solo en este documento")
    system_prompt: str | None = Field(
        None,
        max_length=MAX_PROMPT_CHARS,
        description="Opcional: instrucciones extra para el modelo. Se añaden a las reglas fijas "
        "(citar y abstenerse), no las reemplazan. Vacío = sin extras; omitido = las de por defecto.",
    )

    full_system_prompt: str | None = Field(
        None,
        max_length=MAX_FULL_PROMPT_CHARS,
        description="Prompt completo del modelo. Un campo vacío usa el prompt completo por defecto.",
    )
    local_model: str | None = Field(
        None, max_length=100, description="Modelo local de redacción anunciado en /health."
    )


class Citation(BaseModel):
    id: int  # número [n] que usa la respuesta
    chunk_id: str
    source: str
    title: str
    text: str
    score: float
    page: int | None = None


class QueryOut(BaseModel):
    answer: str
    abstained: bool
    citations: list[Citation]
    local_model: str | None = None
    min_score: float


class IngestOut(BaseModel):
    documents: int
    chunks: int
    total_chunks: int
    skipped: list[str]


# ---------- Errores comunes ----------


def _provider_error(exc: Exception) -> HTTPException:
    if isinstance(exc, openrouter.OpenRouterError):
        return HTTPException(exc.status_code, str(exc))
    if isinstance(exc, LocalGenerationError):
        return HTTPException(503, str(exc))
    if isinstance(exc, MissingAPIKey):
        return HTTPException(503, str(exc))
    if isinstance(exc, genai_errors.APIError):
        if exc.code in (400, 401, 403) and "key" in str(exc).lower():
            return HTTPException(503, "La GOOGLE_API_KEY no es válida.")
        if exc.code == 429:
            return HTTPException(503, "Se agotó la cuota de Google AI. Espera un minuto y vuelve a intentar.")
        if exc.code == 503:
            return HTTPException(503, "Gemini está saturado en este momento. Espera unos segundos y vuelve a preguntar.")
        return HTTPException(502, f"Error de Google AI: {exc.message or exc}")
    return HTTPException(500, str(exc))


# ---------- Endpoints ----------


@app.get("/health")
def health():
    try:
        chunks = store.count()
        chroma_ok = True
    except Exception:  # noqa: BLE001
        chunks, chroma_ok = 0, False
    return {
        "status": "ok",
        "chroma": chroma_ok,
        "chunks": chunks,
        "api_key": config.google_api_key() is not None,
        "openrouter_api_key": config.openrouter_api_key() is not None,
        "embed_provider": config.EMBED_PROVIDER,
        "gen_provider": config.GEN_PROVIDER,
        "embed_model": config.ACTIVE_EMBED_MODEL,
        "gen_model": config.ACTIVE_GEN_MODEL,
        "local_models": list(config.LOCAL_MODEL_DIRECTORIES) if config.GEN_PROVIDER == "local" else [],
        "gen_fallback": config.OPENROUTER_FALLBACK_MODEL if config.GEN_PROVIDER == "openrouter" else "",
    }


@app.post("/ingest", response_model=IngestOut)
async def ingest(
    files: list[UploadFile] | None = File(None, description="Archivos .txt, .md o .pdf"),
    paths: list[str] | None = Form(None, description="Rutas dentro de data/ (p. ej. 'jugador.md'). Usa '*' para toda la carpeta."),
):
    documents: list[tuple[str, bytes]] = []
    skipped: list[str] = []

    for f in files or []:
        name = Path(f.filename or "").name
        if Path(name).suffix.lower() not in config.ALLOWED_EXTENSIONS:
            skipped.append(f"{name} (formato no soportado)")
            continue
        documents.append((name, await f.read()))

    for p in paths or []:
        if p.strip() == "*":
            candidates = sorted(x.resolve() for x in config.DATA_DIR.rglob("*") if x.is_file())
        else:
            candidates = [(config.DATA_DIR / p).resolve()]
        for path in candidates:
            if not path.is_relative_to(config.DATA_DIR.resolve()) or not path.is_file():
                skipped.append(f"{p} (no existe dentro de data/)")
            elif path.suffix.lower() not in config.ALLOWED_EXTENSIONS:
                skipped.append(f"{path.name} (formato no soportado)")
            else:
                documents.append((path.relative_to(config.DATA_DIR.resolve()).as_posix(), path.read_bytes()))

    if not documents:
        raise HTTPException(400, "No llegó ningún documento válido (.txt, .md o .pdf).")

    all_chunks = []
    indexed_docs = 0
    for name, data in documents:
        chunks = chunk_document(name, data, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        if not chunks:
            skipped.append(f"{name} (sin texto extraíble)")
            continue
        all_chunks.extend(chunks)
        indexed_docs += 1

    if not all_chunks:
        raise HTTPException(400, "Los documentos no tienen texto. ¿Es un PDF escaneado?")

    try:
        vectors = embed_documents([c.text for c in all_chunks])
    except Exception as exc:  # noqa: BLE001
        raise _provider_error(exc) from exc

    store.add_chunks(all_chunks, vectors)
    return IngestOut(documents=indexed_docs, chunks=len(all_chunks), total_chunks=store.count(), skipped=skipped)


@app.post("/query", response_model=QueryOut)
def query(body: QueryIn):
    question = body.question.strip()
    if not question:
        raise HTTPException(400, "La pregunta está vacía.")
    model_path = None
    if body.local_model is not None:
        if config.GEN_PROVIDER != "local" or body.local_model not in config.LOCAL_MODEL_DIRECTORIES:
            raise HTTPException(400, "Ese modelo local no está disponible.")
        model_path = config.LOCAL_MODEL_DIRECTORIES[body.local_model]
    if store.count() == 0:
        raise HTTPException(409, "El índice está vacío. Primero indexa documentos con /ingest.")

    top_k = body.top_k or config.TOP_K
    fact = team_facts.resolve(question, body.source)
    try:
        vector = embed_query(question)
        if fact:
            document, label = fact
            for hit in store.query(vector, 10, document):
                evidence = team_facts.excerpt(hit.text, label)
                if evidence:
                    citation = Citation(id=1, chunk_id=hit.id, source=hit.source, title=hit.title,
                                        text=hit.text, score=hit.score, page=hit.page)
                    return QueryOut(answer=f"{evidence} [1]", abstained=False,
                                    citations=[citation], min_score=config.MIN_SCORE)
        hits = store.query(vector, top_k, body.source)
    except Exception as exc:  # noqa: BLE001
        raise _provider_error(exc) from exc

    citations = [
        Citation(id=n, chunk_id=h.id, source=h.source, title=h.title, text=h.text, score=h.score, page=h.page)
        for n, h in enumerate(hits, start=1)
    ]

    # Abstención 1: ningún chunk se parece lo suficiente a la pregunta.
    if not hits or hits[0].score < config.MIN_SCORE:
        return QueryOut(answer=ABSTAIN_LOW_SCORE, abstained=True, citations=citations, min_score=config.MIN_SCORE)

    # Abstención 2: el modelo indica que los fragmentos no contienen la respuesta.
    try:
        text, abstained = answer(
            question, hits, body.system_prompt,
            full_system_prompt=body.full_system_prompt, local_model_path=model_path,
        )
    except Exception as exc:  # noqa: BLE001
        raise _provider_error(exc) from exc
    return QueryOut(
        answer=text, abstained=abstained, citations=citations, min_score=config.MIN_SCORE,
        local_model=(body.local_model or config.LOCAL_GEN_MODEL) if config.GEN_PROVIDER == "local" else None,
    )


@app.get("/prompt")
def get_prompt():
    """Prompt completo y valores para clientes de instrucciones adicionales."""
    return {
        "rules": SYSTEM,
        "default": DEFAULT_PROMPT,
        "max_chars": MAX_PROMPT_CHARS,
        "full_default": FULL_DEFAULT_PROMPT,
        "full_max_chars": MAX_FULL_PROMPT_CHARS,
    }


@app.get("/sources")
def list_sources():
    """Documentos indexados y cuántos chunks tiene cada uno."""
    return store.sources()


@app.delete("/sources/{source:path}")
def remove_source(source: str):
    """Borra un documento del índice sin reconstruir toda la colección."""
    removed = store.delete_source(source)
    if removed == 0:
        raise HTTPException(404, f"No hay chunks de '{source}' en el índice.")
    return {"source": source, "deleted_chunks": removed, "total_chunks": store.count()}
