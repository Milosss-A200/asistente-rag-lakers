"""Embeddings de documentos y preguntas con el mismo modelo."""

import time

from google import genai
from google.genai import errors, types

from . import config, local_embed, openrouter


class MissingAPIKey(RuntimeError):
    pass


_client: genai.Client | None = None


def client() -> genai.Client:
    """Cliente de Google AI compartido por embeddings y generación."""
    global _client
    key = config.google_api_key()
    if not key:
        raise MissingAPIKey("Falta GOOGLE_API_KEY en el archivo .env de la API.")
    if _client is None:
        _client = genai.Client(api_key=key)
    return _client


def _embed_batch(texts: list[str], task_type: str) -> list[list[float]]:
    if config.EMBED_PROVIDER == "local":
        prefix = "query" if task_type == "RETRIEVAL_QUERY" else "passage"
        return local_embed.embed(texts, prefix)
    if config.EMBED_PROVIDER == "openrouter":
        response = openrouter.request(
            "embeddings",
            {"model": config.OPENROUTER_EMBED_MODEL, "input": texts},
        )
        try:
            data = sorted(response["data"], key=lambda item: item["index"])
            if [item["index"] for item in data] != list(range(len(texts))):
                raise ValueError("Faltan vectores en la respuesta")
            return [item["embedding"] for item in data]
        except (KeyError, TypeError, ValueError) as exc:
            raise openrouter.OpenRouterError("OpenRouter devolvió embeddings incompletos.") from exc

    for attempt in range(5):
        try:
            response = client().models.embed_content(
                model=config.EMBED_MODEL,
                contents=texts,
                config=types.EmbedContentConfig(task_type=task_type),
            )
            return [list(e.values) for e in response.embeddings]
        except errors.ClientError as exc:
            # 429 = cuota agotada momentáneamente: esperar y reintentar.
            if exc.code == 429 and attempt < 4:
                time.sleep(2 ** attempt * 5)
                continue
            raise
    raise RuntimeError("No se pudieron calcular los embeddings")


def embed_documents(texts: list[str]) -> list[list[float]]:
    vectors: list[list[float]] = []
    for i in range(0, len(texts), config.EMBED_BATCH):
        vectors.extend(_embed_batch(texts[i : i + config.EMBED_BATCH], "RETRIEVAL_DOCUMENT"))
    return vectors


def embed_query(question: str) -> list[float]:
    return _embed_batch([question], "RETRIEVAL_QUERY")[0]
