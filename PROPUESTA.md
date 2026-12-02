# Propuesta: asistente RAG sobre los jugadores de Los Angeles Lakers

## Idea

Un asistente que responde preguntas sobre los jugadores de **Los Angeles Lakers
(temporada 2026-27)** usando solo un conjunto propio de documentos. Cada
respuesta indica de qué documento sale cada dato, y si la información no está
en los documentos, el asistente lo dice en lugar de inventarla.

## Problema

Un aficionado o un estudiante que quiere saber algo concreto de un jugador
tiene dos opciones, y las dos fallan:

- **Buscar en varias páginas** (Wikipedia, sitios de estadísticas, noticias):
  es lento y la información está dispersa.
- **Preguntar a un chatbot general:** responde rápido, pero no dice de dónde
  saca el dato y puede inventar cifras, sobre todo de temporadas recientes.

## Solución propuesta

Un sistema **RAG** (generación aumentada por recuperación):

1. Se reúne un corpus de documentos sobre el equipo: la plantilla y una ficha
   por jugador.
2. Los documentos se dividen en fragmentos y se convierten en vectores con
   Google AI (`gemini-embedding-001`), que se guardan en ChromaDB.
3. Ante una pregunta, el sistema busca los fragmentos más parecidos y se los
   pasa a Gemini, que responde en español usando solo esa evidencia y con
   citas `[1]`, `[2]`.
4. Si ningún fragmento es relevante, o si los fragmentos no contienen la
   respuesta, el sistema se abstiene.

## Usuarios

- Aficionados que quieren consultar datos de un jugador: posición, estatura,
  trayectoria, estadísticas, premios.
- Estudiantes o periodistas que necesitan un dato con su fuente para citarlo.

## Alcance

| Incluido | No incluido |
|---|---|
| Plantilla 2026-27: 18 jugadores con dorsal y posición, más el entrenador | Resultados de partidos en vivo |
| Fichas detalladas de 6 jugadores: Dončić, Reaves, Bronny James, Kessler, Vanderbilt y Sexton | Otros equipos de la NBA |
| Datos personales, formación, carrera, estadísticas, premios y curiosidades | Predicciones u opiniones |
| Abstención cuando el dato no está en el corpus | Actualización automática desde internet |

## Fuentes de información

El corpus son 7 documentos Markdown, con unas 5.400 palabras en total. Son
resúmenes propios de artículos de **Wikipedia** en español e inglés,
consultados en noviembre de 2026. Wikipedia usa la licencia CC BY-SA 4.0,
que permite reutilizar el contenido citando la fuente, y cada archivo lleva
la cita y la licencia al inicio. Las URLs exactas están en la tabla de abajo.

| Documento | Fuente |
|---|---|
| Plantilla de los Lakers 2026-27 | https://es.wikipedia.org/wiki/Los_Angeles_Lakers |
| Luka Dončić | https://es.wikipedia.org/wiki/Luka_Dončić |
| Austin Reaves | https://es.wikipedia.org/wiki/Austin_Reaves |
| Bronny James | https://es.wikipedia.org/wiki/Bronny_James |
| Walker Kessler | https://es.wikipedia.org/wiki/Walker_Kessler |
| Collin Sexton | https://es.wikipedia.org/wiki/Collin_Sexton |
| Jarred Vanderbilt | https://es.wikipedia.org/wiki/Jarred_Vanderbilt |

Para los datos más recientes también se usaron las versiones en inglés de cada
artículo (`en.wikipedia.org`).

## Arquitectura

```
Usuario ──▶ Streamlit (interfaz) ──HTTP──▶ FastAPI (API)
                                            ├──▶ Google AI: embeddings (gemini-embedding-001)
                                            ├──▶ ChromaDB: guarda y busca los vectores
                                            └──▶ Google AI: Gemini (redacta la respuesta)
```

| Componente | Función |
|---|---|
| **Streamlit** | Interfaz para subir documentos, hacer preguntas y ver la respuesta con sus citas y scores |
| **FastAPI** | API con `/health`, `/ingest` y `/query`; es la única que habla con Google AI y con Chroma |
| **Google AI** | Convierte fragmentos y preguntas en vectores (embeddings) y, con Gemini, redacta la respuesta |
| **ChromaDB** | Guarda en disco los vectores, el texto y el origen de cada fragmento, y devuelve los más parecidos a la pregunta |

## Ejemplos de uso

| Pregunta | Comportamiento esperado |
|---|---|
| ¿Cuánto mide Walker Kessler y cómo llegó a los Lakers? | Responde con la cita de su ficha |
| ¿Qué le pasó a Bronny James en julio de 2023? | Responde con la cita de su ficha |
| ¿Quién es el entrenador de los Lakers? | Responde con la cita de la plantilla |
| ¿Cuántos puntos promedia Quentin Grimes? | Se abstiene: Grimes no tiene ficha en el corpus |
| ¿Cuál es la receta del mole poblano? | Se abstiene: la pregunta no es del tema |

## Criterios de éxito

- Las preguntas sobre datos del corpus se responden en español, con citas
  `[n]` a los fragmentos correctos.
- Las preguntas fuera del tema, o sin dato en el corpus, se abstienen y no
  inventan información.
- El índice se conserva al reiniciar la API.
- Otra persona puede instalarlo y usarlo con su propia clave siguiendo el
  README.

## Limitaciones

- Solo sabe lo que está en el corpus. Si un jugador cambia de equipo, hay que
  actualizar el documento y volver a indexarlo.
- Depende de la API de Google AI: necesita una clave y conexión a internet, y
  el plan gratuito limita las peticiones por minuto.
- Algunos datos de 2026 conviene verificarlos contra la fuente original.

## Posibles mejoras

- Añadir fichas para el resto de la plantilla y reportes de partidos.
- Incorporar más fuentes además de Wikipedia, como estadísticas oficiales o
  notas de prensa del equipo.
- Filtrar las preguntas por jugador desde la interfaz.
- Empaquetar la API y la interfaz con Docker Compose.
