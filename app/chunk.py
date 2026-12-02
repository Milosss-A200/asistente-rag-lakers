"""Lectura de documentos (.txt, .md, .pdf) y troceado en chunks con solape."""

import io
import re
from dataclasses import dataclass, field

from pypdf import PdfReader


@dataclass
class Chunk:
    text: str
    source: str  # nombre del archivo de origen
    index: int  # posición del chunk dentro del documento
    title: str = ""
    page: int | None = None
    extra: dict = field(default_factory=dict)


def read_document(filename: str, data: bytes) -> list[tuple[str, int | None]]:
    """Devuelve una lista de (texto, página). Para .txt/.md la página es None."""
    name = filename.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        pages = [(page.extract_text() or "", i + 1) for i, page in enumerate(reader.pages)]
        return [(t, p) for t, p in pages if t.strip()]
    text = data.decode("utf-8", errors="replace")
    return [(text, None)] if text.strip() else []


def guess_title(filename: str, first_text: str) -> str:
    """Primer encabezado Markdown ('# Nombre') o, si no hay, el nombre del archivo."""
    match = re.search(r"^\s*#\s+(.+)$", first_text, flags=re.MULTILINE)
    if match:
        return match.group(1).strip()
    stem = filename.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    return stem.replace("_", " ").replace("-", " ").strip()


def split_words(text: str, size: int, overlap: int) -> list[str]:
    """Ventanas de `size` palabras; cada una repite `overlap` palabras de la anterior."""
    if overlap >= size:
        raise ValueError("CHUNK_OVERLAP debe ser menor que CHUNK_SIZE")
    words = text.split()
    if not words:
        return []
    step = size - overlap
    chunks = []
    for start in range(0, len(words), step):
        piece = words[start : start + size]
        chunks.append(" ".join(piece))
        if start + size >= len(words):
            break
    return chunks


def chunk_document(filename: str, data: bytes, size: int, overlap: int) -> list[Chunk]:
    pages = read_document(filename, data)
    if not pages:
        return []
    title = guess_title(filename, pages[0][0])
    chunks: list[Chunk] = []
    for text, page in pages:
        for piece in split_words(text, size, overlap):
            # Cada chunk lleva el título del documento (el nombre del jugador) para que
            # un fragmento de estadísticas sin el nombre siga apareciendo al preguntar por él.
            if not piece.lstrip("# ").startswith(title):
                piece = f"[{title}] {piece}"
            chunks.append(Chunk(text=piece, source=filename, index=len(chunks), title=title, page=page))
    return chunks
