"""Resuelve consultas breves de equipo con evidencia explícita del índice."""

import re
import unicodedata

TEAM = r"(?:los lakers|lakers|el equipo)"
SEASON = r"(?:de la temporada(?: actual)?|(?:en )?esta temporada|en (?:la temporada )?2026-27|actualmente|ahora)"
LEADER_PREFIX = r"(?:(?:quien )?(?:(?:es|fue|tiene|lleva|dio|da|reparte|anota|metio|captura) )?(?:el )?)"
LEADER_SCOPE = rf"(?: de {TEAM})?(?: {SEASON})?"
LEADER_DOCUMENT = "lakers_lideres_2026-27.md"

RULES = (
    (rf"{TEAM}|(?:{TEAM} )?desempeno(?: de {TEAM})?"
     rf"|(?:como (?:van|va|andan|anda|les va)|que tal(?: (?:van|va))?)(?: {TEAM})?(?: {SEASON})?",
     "lakers_desempeno_2026-27.md", "Desempeño actual"),
    (rf"(?:cuando|cuanto|en que ano) (?:(?:se fundaron|se fundo|se crearon|se creo)(?: {TEAM})?"
     rf"|(?:fundaron|crearon) (?:a )?{TEAM})|(?:ano de )?fundacion(?: de {TEAM})?",
     "lakers_historia.md", "Fundación"),
    (rf"(?:cuantos )?puntos(?:(?: anoto| anotaron| metio| metieron| hizo| hicieron)?(?: {TEAM})?| de {TEAM})"
     rf" en (?:sus|los) ultimos (?:4|cuatro) (?:partidos|juegos)(?: de {TEAM})?",
     "lakers_resultados_2026-27.md", "Puntos en los últimos cuatro partidos"),
    (rf"{LEADER_PREFIX}(?:(?:mayor|maximo|mejor) asistidor|lid(?:er|era) en asistencias|mas (?:asistencias|pases de gol))"
     rf"(?: totales| por (?:partido|juego))?{LEADER_SCOPE}",
     LEADER_DOCUMENT, "Líder en asistencias"),
    (rf"{LEADER_PREFIX}(?:(?:mayor|maximo|mejor) anotador|lid(?:er|era) en (?:puntos|anotacion)|mas puntos)"
     rf"(?: por (?:partido|juego))?{LEADER_SCOPE}",
     LEADER_DOCUMENT, "Líder en puntos"),
    (rf"{LEADER_PREFIX}(?:(?:mayor|maximo|mejor) reboteador|lid(?:er|era) en rebotes|mas rebotes)"
     rf"(?: por (?:partido|juego))?{LEADER_SCOPE}",
     LEADER_DOCUMENT, "Líder en rebotes"),
)


def normalize_question(question: str) -> str:
    normalized = unicodedata.normalize("NFKD", question.casefold())
    plain = "".join(char for char in normalized if not unicodedata.combining(char))
    plain = re.sub(r"[¿?¡!.,:;]+", " ", plain)
    plain = " ".join(plain.split())
    plain = re.sub(r"^(?:(?:y|oye|dime|ahora dime|por favor) )+", "", plain)
    plain = plain.removesuffix(" por favor")
    return plain


def resolve(question: str, source: str | None) -> tuple[str, str] | None:
    plain = normalize_question(question)
    for pattern, document, label in RULES:
        if re.fullmatch(pattern, plain):
            if source == "lakers_desempeno_2026-27.md" and label == "Puntos en los últimos cuatro partidos":
                return source, label
            return (document, label) if source in (None, document) else None
    return None


def excerpt(text: str, label: str) -> str | None:
    match = re.search(rf"\*\*{re.escape(label)}\.\*\* (.*?)(?=\s+(?:\*\*|#{{1,6}} |\| )|$)", text)
    return match[1].strip() if match else None
