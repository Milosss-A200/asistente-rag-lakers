# 2. Cómo funciona

## Arquitectura

```
Usuario ──▶ Streamlit :8501 ──HTTP──▶ FastAPI :8000
                                        ├──▶ Google AI: gemini-embedding-001 (texto → vector)
                                        ├──▶ ChromaDB: carpeta chroma/ (guarda y busca vectores)
                                        └──▶ Google AI: gemini-4-hydrogen (redacta la respuesta)
```

Streamlit **nunca** habla directamente con Chroma ni con Google AI. Todo pasa
por la API, y solo la API conoce la clave (`GOOGLE_API_KEY`, en `.env`).

## Recorrido de los datos

**Al indexar** (`POST /ingest`, botón *Indexar* en Streamlit):

1. Se lee cada archivo: `.md`, `.txt` o `.pdf` con texto.
2. Se parte en chunks de 300 palabras con 60 de solape. Cada chunk empieza
   con el nombre del jugador: `[Austin Reaves] ...`.
3. Google AI convierte cada chunk en un vector de 3.072 números
   (`task_type=RETRIEVAL_DOCUMENT`).
4. Chroma guarda el vector, el texto y los metadatos (`source`, `title` y
   `chunk`). Si el archivo ya estaba indexado, sus chunks viejos se
   reemplazan.

Con el corpus actual quedan **25 chunks** a partir de 7 documentos.

**Al preguntar** (`POST /query`, caja de chat en Streamlit):

1. La pregunta se convierte en vector con **el mismo modelo**
   (`task_type=RETRIEVAL_QUERY`).
2. Chroma devuelve los 4 chunks más parecidos (top-k), cada uno con un score
   de similitud coseno de 0 a 1.
3. **Filtro 1:** si el mejor score es menor que 0,60, la pregunta no tiene que
   ver con el corpus. El sistema se abstiene sin llamar a Gemini.
4. **Filtro 2:** Gemini recibe los chunks numerados `[1]` a `[4]` y la orden
   de responder solo con ellos. Si no alcanzan, devuelve la marca
   `[[SIN_EVIDENCIA]]` y la API la convierte en una abstención.
5. La API devuelve `answer`, `abstained` y `citations` (`id`, `source`,
   `text` y `score`), y Streamlit lo muestra.

## Mapa de archivos

```
rag-app/
├── .contexto/            ← esta carpeta (contexto para humanos)
├── app/                  ← la API
│   ├── config.py         variables de entorno y valores por defecto
│   ├── chunk.py          lee .txt/.md/.pdf y los parte en chunks con solape
│   ├── embed.py          cliente de Google AI para embeddings (lotes + reintentos ante error 429)
│   ├── store.py          ChromaDB: guardar, buscar, listar y borrar documentos
│   ├── generate.py       reglas fijas + prompt editable (temporada 2026-27), citas, abstención y reintentos ante 429/503
│   └── main.py           FastAPI: /health, /ingest, /query, /sources
├── ui/
│   └── streamlit_app.py  interfaz con dos pestañas: Preguntar y Documentos
├── data/                 corpus (7 .md de los Lakers)
├── chroma/               índice vectorial (NO se sube a git; se regenera indexando)
├── venv/                 entorno virtual de Python (NO se sube a git)
├── .env                  la clave de Google (NO se sube a git)
├── .env.example          plantilla del .env
├── requirements.txt      dependencias con versiones probadas
├── README.md             instalación, uso y decisiones de diseño
└── PROPUESTA.md          la idea del proyecto, contada para el profesor
```

## Endpoints

| Método y ruta | Qué hace |
|---|---|
| `GET /health` | Estado de la API, Chroma, la clave y los modelos, y número de chunks |
| `POST /ingest` | Indexa archivos subidos (`files`) o rutas dentro de `data/` (`paths`, con `*` para todos) |
| `POST /query` | Recibe `{"question": "...", "top_k": 4, "source": null, "system_prompt": null}` y responde con citas |
| `GET /prompt` | Devuelve las reglas fijas y el prompt editable por defecto (el que muestra Streamlit) |
| `GET /sources` | Lista los documentos indexados y cuántos chunks tiene cada uno |
| `DELETE /sources/{archivo}` | Borra un documento del índice sin reconstruir la colección |

La documentación interactiva está en http://localhost:8000/docs.

## Configuración (`.env`)

| Variable | Por defecto | Para qué |
|---|---|---|
| `GOOGLE_API_KEY` | (vacía) | Clave de Google AI Studio. También acepta `GEMINI_API_KEY` |
| `EMBED_MODEL` | `gemini-embedding-001` | Modelo de embeddings |
| `GEN_MODEL` | `gemini-4-hydrogen` | Modelo que redacta la respuesta |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 300 / 60 | Tamaño y solape de los chunks, en palabras |
| `TOP_K` | 4 | Chunks que se recuperan por pregunta |
| `MIN_SCORE` | 0,60 | Umbral del filtro 1 de abstención |
| `API_URL` | `http://localhost:8000` | Dirección de la API que usa Streamlit |

Si cambias `CHUNK_SIZE`, `CHUNK_OVERLAP` o `EMBED_MODEL`, hay que **volver a
indexar**: borra la carpeta `chroma/` y pulsa *Indexar la carpeta data/*.
