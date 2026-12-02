"""Generación con Gemini anclada en los chunks recuperados, con abstención."""

from google.genai import types

from . import config
from .embed import client
from .store import Hit

ABSTAIN_MARK = "[[SIN_EVIDENCIA]]"

ABSTAIN_LOW_SCORE = (
    "No encontré información sobre eso en los documentos del equipo, así que prefiero "
    "no responder. Prueba a preguntar por un jugador o un dato que esté en el corpus."
)
ABSTAIN_MODEL = (
    "Los documentos recuperados no contienen la respuesta a tu pregunta, así que "
    "no voy a inventarla."
)

SYSTEM = f"""Eres un asistente que responde preguntas sobre los jugadores de un equipo de basquetbol.
Reglas obligatorias:
1. Responde SOLO con la información de los fragmentos numerados que se te dan. No uses conocimiento propio.
2. Responde en español, de forma breve y clara.
3. Después de cada dato pon la cita del fragmento del que sale, por ejemplo [1] o [2][3].
4. Si los fragmentos no contienen la respuesta, responde exactamente {ABSTAIN_MARK} y nada más.
5. Si la respuesta es solo parcial, da lo que sí está en los fragmentos y di qué falta."""


def build_prompt(question: str, hits: list[Hit]) -> str:
    blocks = []
    for n, h in enumerate(hits, start=1):
        origin = h.source + (f", pág. {h.page}" if h.page else "")
        blocks.append(f"[{n}] ({origin})\n{h.text}")
    context = "\n\n".join(blocks)
    return f"Fragmentos:\n\n{context}\n\nPregunta: {question}"


def answer(question: str, hits: list[Hit]) -> tuple[str, bool]:
    """Devuelve (respuesta, se_abstuvo)."""
    response = client().models.generate_content(
        model=config.GEN_MODEL,
        contents=build_prompt(question, hits),
        config=types.GenerateContentConfig(system_instruction=SYSTEM, temperature=0.2),
    )
    # Solo partes de texto (los modelos con razonamiento pueden traer otras partes).
    parts = response.candidates[0].content.parts if response.candidates else []
    text = "".join(p.text for p in parts or [] if getattr(p, "text", None)).strip()
    if not text or ABSTAIN_MARK in text:
        return ABSTAIN_MODEL, True
    return text, False
