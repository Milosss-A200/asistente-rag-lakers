# 1. Resumen

## Qué es

Un **sistema RAG** (generación aumentada por recuperación) que responde
preguntas sobre los **jugadores de Los Angeles Lakers en la temporada
2026-27**. Responde solo con la información de sus propios documentos, cita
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

Todo el corpus viene de **Wikipedia**, en español y en inglés, consultada en
noviembre de 2026. Son 7 archivos Markdown en `data/`, con unas 5.400
palabras en total:

| Archivo | Fuente principal |
|---|---|
| `plantilla_lakers_2026-27.md` | https://es.wikipedia.org/wiki/Los_Angeles_Lakers |
| `luka_doncic.md` | https://es.wikipedia.org/wiki/Luka_Dončić |
| `austin_reaves.md` | https://es.wikipedia.org/wiki/Austin_Reaves |
| `bronny_james.md` | https://es.wikipedia.org/wiki/Bronny_James |
| `walker_kessler.md` | https://es.wikipedia.org/wiki/Walker_Kessler |
| `collin_sexton.md` | https://es.wikipedia.org/wiki/Collin_Sexton |
| `jarred_vanderbilt.md` | https://es.wikipedia.org/wiki/Jarred_Vanderbilt |

- Los textos son **resúmenes propios**, no copias literales. Cada ficha sigue
  las mismas secciones: datos personales, formación, carrera, estadísticas,
  premios y curiosidades.
- La versión inglesa de cada artículo (`en.wikipedia.org`) se usó para
  completar lo más reciente, como los fichajes de julio de 2026 y el inicio
  de la temporada 2026-27.
- Wikipedia usa la licencia **CC BY-SA 4.0**, que permite reutilizar citando
  la fuente. Cada archivo lleva la cita al inicio.
- **La app no consulta internet al responder.** Solo usa estos archivos, ya
  convertidos en vectores. Si algo cambia en la realidad, hay que actualizar
  el archivo y volver a indexarlo.
- Algunos datos de 2026 salieron de resúmenes automáticos de las páginas y no
  del texto literal. Conviene verificarlos en Wikipedia antes de citarlos
  como definitivos.
