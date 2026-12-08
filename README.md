# RAG de jugadores

Sistema RAG que responde preguntas sobre los **jugadores de un equipo de basquetbol** usando
solo los documentos del corpus (fichas, biografías, estadísticas). Cada
respuesta trae citas `[n]` a los fragmentos de donde sale, y si los documentos
no contienen la respuesta, el sistema **se abstiene** en lugar de inventar.

> ¿Llegas nuevo al proyecto? Lee primero [.contexto/](.contexto/README.md):
> qué es, de dónde sale la información, por qué está hecho así y qué falta.

```
Streamlit (8501) ──HTTP──▶ FastAPI (8000) ──▶ Google AI: embeddings + Gemini
                                         └──▶ ChromaDB (carpeta chroma/)
```

| Pieza | Qué hace |
|---|---|
| **Streamlit** (`ui/streamlit_app.py`) | Subir documentos, preguntar, ver respuesta, citas y scores. Solo llama a la API. |
| **FastAPI** (`app/main.py`) | `GET /health`, `POST /ingest`, `POST /query` (más `GET /sources` y `DELETE /sources/{source}`). |
| **Google AI** (`app/embed.py`, `app/generate.py`) | `gemini-embedding-001` vectoriza chunks y preguntas (mismo modelo); `gemini-4-hydrogen` redacta la respuesta. |
| **ChromaDB** (`app/store.py`) | Guarda vectores, texto y metadatos (`source`, `title`, `chunk`, `page`) en disco y busca los top-k por similitud coseno. Los vectores se le pasan explícitamente; no usa su embedder por defecto. |

## Video de prueba: cómo funciona la IA

En este video se ve el asistente funcionando: se hacen preguntas, responde con citas a los documentos y se abstiene cuando la información no está en el corpus.

▶️ **[Ver el video de prueba](https://alumnosuady-my.sharepoint.com/:v:/r/personal/a23216322_alumnos_uady_mx/_layouts/15/stream.aspx?id=%2Fpersonal%2Fa23216322_alumnos_uady_mx%2FDocuments%2FIA%2FMi%20peli%CC%81cula.mov&nav=eyJyZWZlcnJhbEluZm8iOnsicmVmZXJyYWxBcHAiOiJTdHJlYW1XZWJBcHAiLCJyZWZlcnJhbFZpZXciOiJTaGFyZURpYWxvZy1MaW5rIiwicmVmZXJyYWxBcHBQbGF0Zm9ybSI6IldlYiIsInJlZmVycmFsTW9kZSI6InZpZXcifX0%3D&share=cQoqYb2sap3qQ5xaP-oiMC6XEgUDGJu4wyiUrBiB4n6v1-u9sw)** (OneDrive / Microsoft Stream de la UADY)

## Puesta en marcha (Windows / PowerShell)

Requiere Python 3.10+ (probado con 3.14) y una clave gratuita de
[Google AI Studio](https://aistudio.google.com/apikey).

**Obtener la clave:** entra a https://aistudio.google.com/apikey con una cuenta
de Google, acepta los términos, pulsa *Create API key* y luego *Copiar clave*.
La pegarás en el archivo `.env` (paso de abajo), después de `GOOGLE_API_KEY=`,
sin espacios ni comillas. No la compartas ni la subas a git.

```powershell
cd proyecto_final\rag-app
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env      # abre .env y pega tu GOOGLE_API_KEY
```

Si PowerShell no deja activar el entorno: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process`.

En macOS / Linux: `python3 -m venv venv`, `source venv/bin/activate`, `cp .env.example .env`.

Levanta la API y la interfaz en **dos terminales** (ambas con el venv activado,
dentro de `proyecto_final/rag-app`):

```powershell
uvicorn app.main:app --reload --port 8000
```

```powershell
streamlit run ui/streamlit_app.py
```

- Interfaz: http://localhost:8501
- Documentación de la API: http://localhost:8000/docs

## Uso

1. Pon el corpus en `data/` (archivos `.md`, `.txt` o `.pdf`, uno por jugador).
2. En Streamlit, pestaña **Documentos** → *Indexar la carpeta data/* (o sube
   archivos sueltos).
3. Pestaña **Preguntar** → escribe, por ejemplo, *¿En qué posición juega X?*

Lo mismo desde la API:

```powershell
curl.exe -X POST http://localhost:8000/ingest -F "paths=*"
curl.exe -X POST http://localhost:8000/query -H "Content-Type: application/json" -d '{\"question\": \"¿En qué club se formó X?\", \"top_k\": 4}'
```

`/query` responde con `answer`, `abstained` y `citations` (cada una con `id`,
`source`, `text` y `score`).

## Decisiones de diseño

**Troceado.** 300 palabras por chunk con 60 de solape (`CHUNK_SIZE`,
`CHUNK_OVERLAP`). Una ficha de jugador tiene secciones cortas (datos
personales, trayectoria, estadísticas, palmarés); 300 palabras abarcan una o
dos secciones completas, así cada chunk tiene contexto suficiente para
responder. El solape evita que un dato quede partido entre dos chunks. Cada
chunk guarda el nombre del archivo (`source`) y el título (primer `# encabezado`
del Markdown, normalmente el nombre del jugador). Además, el texto de cada chunk
empieza con `[Nombre del jugador]`. Así, un fragmento de estadísticas que no
repite el nombre sigue apareciendo cuando se pregunta por ese jugador.

## Corpus incluido

`data/` contiene 7 documentos (unas 5.400 palabras, 25 chunks): la plantilla
de Los Angeles Lakers 2026-27 y las fichas de Luka Dončić, Austin Reaves,
Bronny James, Walker Kessler, Jarred Vanderbilt y Collin Sexton. Son resúmenes
propios de artículos de Wikipedia (licencia CC BY-SA 4.0), consultados en
noviembre de 2026.

Preguntas de prueba:

- ¿Cuánto mide Walker Kessler y cómo llegó a los Lakers?
- ¿Qué récord tiene Austin Reaves como jugador no elegido en el draft?
- ¿Quién es el entrenador de los Lakers?
- **Fuera de dominio (debe abstenerse):** ¿Cuál es la receta del mole poblano?
- **Del tema pero sin dato en el corpus (debe abstenerse):** ¿Cuántos puntos promedia Quentin Grimes?

**Recuperación.** Top-k = 4 por defecto (configurable de 1 a 10). El score es
la similitud coseno (1 − distancia de Chroma).

**Regla de abstención** (dos filtros):
1. Si el mejor chunk tiene score menor que `MIN_SCORE` (0,60 por defecto), la
   pregunta no tiene que ver con el corpus: no se llama a Gemini y se responde
   que no hay información.
2. Si pasa el umbral, Gemini recibe solo los chunks numerados con la orden de
   usar únicamente esa evidencia. Si no basta, debe contestar la marca
   `[[SIN_EVIDENCIA]]`, y la API la convierte en una abstención explícita.

Si cambias de corpus, ajusta `MIN_SCORE` en `.env` mirando los scores que
muestra la interfaz para preguntas dentro y fuera del tema.

Scores medidos con el corpus de los Lakers (mejor chunk), que justifican el umbral de 0,60:

| Pregunta | Mejor score | Resultado |
|---|---|---|
| ¿Cuánto mide Walker Kessler y cómo llegó a los Lakers? | 0,817 | Responde con citas |
| ¿Qué le pasó a Bronny James en julio de 2023? | 0,774 | Responde con citas |
| ¿Quién es el entrenador de los Lakers? | 0,724 | Responde con citas |
| ¿Cuántos puntos promedia Quentin Grimes? | 0,650 | Pasa el umbral, pero Gemini se abstiene (filtro 2) |
| ¿Quién ganó el Mundial de fútbol de 2022? | 0,575 | Se abstiene por score (filtro 1) |
| ¿Cuál es la receta del mole poblano? | 0,517 | Se abstiene por score (filtro 1) |

**Prompt editable.** En la barra lateral de Streamlit, la sección *Prompt del
asistente* permite cambiar las instrucciones que recibe Gemini. Por defecto
le indica que la **temporada actual es la 2026-27**, que diga de qué
temporada es cada estadística y que avise cuando solo tiene datos de una
temporada anterior, en lugar de presentarlos como actuales. Ese texto se
**añade** a las reglas fijas (responder solo con los fragmentos, citar y
abstenerse), que no se pueden quitar desde la interfaz. Por la API es el
campo opcional `system_prompt` de `POST /query` (hasta 2.000 caracteres): si se
omite se usa el de por defecto, y si va vacío solo se aplican las reglas
fijas. `GET /prompt` devuelve las reglas fijas y el prompt por defecto. El
prompt no inventa datos: si una estadística de 2026-27 no está en el corpus,
el asistente lo dice.

**Reindexar.** Volver a indexar un archivo reemplaza sus chunks anteriores, y
`DELETE /sources/{source}` (botón *Borrar* en la interfaz) quita un documento
sin reconstruir la colección.

## Estructura

```
rag-app/
  app/
    config.py     variables de entorno
    chunk.py      lectura de .txt/.md/.pdf y troceado con solape
    embed.py      embeddings de Google AI (lotes + reintentos ante 429)
    store.py      ChromaDB persistente
    generate.py   prompt con citas y abstención
    main.py       FastAPI
  ui/streamlit_app.py
  data/           corpus
  chroma/         índice (no se sube a git)
```

## Problemas comunes

| Mensaje | Solución |
|---|---|
| *No se puede conectar con la API* | Arranca `uvicorn` en otra terminal. |
| *Falta GOOGLE_API_KEY* | Crea `.env` a partir de `.env.example` y reinicia la API. |
| *Se agotó la cuota de Google AI* | Espera un minuto; el plan gratuito limita peticiones por minuto. |
| *El índice está vacío* | Indexa documentos primero. |
| *sin texto extraíble* | El PDF es escaneado; usa un PDF con texto o un `.md`. |
