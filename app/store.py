"""Índice vectorial persistente con ChromaDB.

Los vectores siempre se calculan con Google AI y se pasan explícitamente
(`embeddings=` / `query_embeddings=`); no se usa el embedder por defecto de Chroma.
"""

from dataclasses import dataclass

import chromadb

from . import config
from .chunk import Chunk


@dataclass
class Hit:
    id: str
    source: str
    title: str
    text: str
    score: float  # similitud coseno: 1 = idéntico, 0 = sin relación
    page: int | None = None


_collection = None


def collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
        _collection = client.get_or_create_collection(
            name=config.COLLECTION,
            embedding_function=None,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def count() -> int:
    return collection().count()


def delete_source(source: str) -> int:
    """Borra todos los chunks de un documento. Devuelve cuántos había."""
    existing = collection().get(where={"source": source}, include=[])
    ids = existing["ids"]
    if ids:
        collection().delete(ids=ids)
    return len(ids)


def add_chunks(chunks: list[Chunk], vectors: list[list[float]]) -> None:
    """Reemplaza los chunks de cada documento (reindexar no deja restos viejos)."""
    for source in {c.source for c in chunks}:
        delete_source(source)
    metadatas = []
    for c in chunks:
        meta = {"source": c.source, "title": c.title, "chunk": c.index}
        if c.page is not None:
            meta["page"] = c.page
        metadatas.append(meta)
    collection().add(
        ids=[f"{c.source}::{c.index}" for c in chunks],
        documents=[c.text for c in chunks],
        embeddings=vectors,
        metadatas=metadatas,
    )


def query(vector: list[float], top_k: int, source: str | None = None) -> list[Hit]:
    if count() == 0:
        return []
    result = collection().query(
        query_embeddings=[vector],
        n_results=min(top_k, count()),
        where={"source": source} if source else None,
        include=["documents", "metadatas", "distances"],
    )
    hits = []
    for id_, doc, meta, dist in zip(
        result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0]
    ):
        hits.append(
            Hit(
                id=id_,
                source=meta["source"],
                title=meta.get("title", ""),
                text=doc,
                score=round(1.0 - dist, 4),
                page=meta.get("page"),
            )
        )
    return hits


def sources() -> list[dict]:
    """Documentos indexados con su número de chunks."""
    data = collection().get(include=["metadatas"])
    summary: dict[str, dict] = {}
    for meta in data["metadatas"]:
        item = summary.setdefault(meta["source"], {"source": meta["source"], "title": meta.get("title", ""), "chunks": 0})
        item["chunks"] += 1
    return sorted(summary.values(), key=lambda s: s["source"])
