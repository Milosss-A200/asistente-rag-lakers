# 1. Resumen

## Qué es

Un **sistema RAG** (generación aumentada por recuperación) que responde
preguntas sobre **Los Angeles Lakers y sus jugadores**. Incluye la temporada
2026-27, la historia de la franquicia y los movimientos de plantilla. Responde solo con la información de sus propios documentos, cita
de dónde sale cada dato con `[1]`, `[2]`… y, si el dato no está en los
documentos, lo dice en lugar de inventarlo.

Ejemplo:

> **Pregunta:** ¿En qué universidad jugó Collin Sexton?
> **Respuesta:** Collin Sexton jugó una sola temporada (2017-18) en la
> Universidad de Alabama, con el equipo Crimson Tide [1].

## De dónde viene

Es el **proyecto final del curso de Inteligencia Artificial** cuyo
repositorio es `github.com/victoruccetina/inteligencia-artificial`. El
enunciado oficial está en ese repositorio, en
`RAG/Proyecto final/proyecto RAG.md`.

Lo que exige el enunciado, en corto:

- **Cuatro componentes obligatorios:** Streamlit (interfaz), FastAPI (API),
  ChromaDB (base de vectores) y Google AI / Gemini (embeddings y respuesta).
- **Endpoints:** `GET /health`, `POST /ingest` y `POST /query`, visibles en
  `/docs`.
- **Corpus:** 5 documentos o más, con varios miles de palabras en total, de
  un tema elegido libremente y que se pueda compartir.
- **Abstención:** si no hay evidencia, el sistema no inventa.
- **Entregables:**
  - Código con README, `requirements.txt` y `.env.example`.
  - El corpus.
  - Capturas de pantalla: Streamlit, la misma pregunta en `/docs` y una
    abstención.
  - Un reporte de una página.

## Tema elegido

Basquetbol. El equipo es **Los Angeles Lakers** y la temporada, la
**2026-27**. La idea es que una persona pueda preguntar cualquier dato de un
jugador del equipo, como posición, estatura, trayectoria, estadísticas o
premios.

## De dónde sale la información

La actualización de diciembre de 2026 contiene 24 archivos Markdown en
`data/`, incluidos documentos sobre resultados, desempeño, historia,
movimientos y líderes estadísticos del equipo. La [plantilla oficial de NBA.com](https://www.nba.com/team/1610612747/lakers/roster)
consultada el 7 de diciembre fija la lista de 18 jugadores y cada uno tiene
una ficha. Las estadísticas de temporada regular 2026-27 por jugador son
de [ESPN](https://www.espn.com/nba/team/stats/_/name/lal) y tienen corte al
6 de diciembre. Los datos de trayectoria remiten a perfiles NBA y a las
universidades donde jugó cada persona. Los antecedentes de las seis fichas
originales conservan sus referencias a Wikipedia (CC BY-SA 4.0).

Al contestar, el RAG recupera fragmentos del corpus local. Para actualizar
las cifras de temporada, modifica los documentos con el nuevo corte y
vuelve a indexar la carpeta.
