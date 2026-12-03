# 3. Decisiones y por qué

| Decisión | Por qué |
|---|---|
| **Los Lakers 2026-27** | Es un equipo muy documentado en Wikipedia en español, con fichas largas y recientes. Lo eligió el equipo entre varias opciones de la NBA |
| **Corpus de Wikipedia** | El enunciado pide material que se pueda compartir. La licencia CC BY-SA 4.0 lo permite citando la fuente |
| **Una ficha por jugador, con las mismas secciones** | Los chunks quedan parecidos entre sí y cada uno trata un tema (carrera, estadísticas…), lo que mejora la búsqueda |
| **Solo 6 fichas detalladas, de 18 jugadores** | Bastan para cumplir el mínimo (5 documentos, miles de palabras) y dejan jugadores sin ficha, como Quentin Grimes, para demostrar la abstención con una pregunta del tema |
| **Chunks de 300 palabras** | Una sección de ficha cabe entera, o cabe con la siguiente. Con menos palabras se pierde contexto; con más, se mezclan temas |
| **Solape de 60 palabras (20 %)** | Evita que un dato quede cortado entre dos chunks |
| **Nombre del jugador al inicio de cada chunk** | Sin él, un chunk de estadísticas no dice de quién es y no aparece al preguntar por ese jugador. Se añadió después de ver que pasaba |
| **`gemini-embedding-001` con `task_type`** | Es el modelo que usan los notebooks del curso. `RETRIEVAL_DOCUMENT` y `RETRIEVAL_QUERY` lo ajustan a documentos y preguntas, siempre con el mismo modelo, como exige el enunciado |
| **`gemini-4-hydrogen`, temperatura 0,2** | Al principio se usó `gemini-3.6-flash`, el modelo del curso; el 2 de diciembre de 2026 se cambió a Gemini 4 Hydrogen. Se cambia con `GEN_MODEL` en `.env` sin volver a indexar, porque solo redacta. Una temperatura baja mantiene la respuesta pegada a los fragmentos |
| **Similitud coseno en Chroma** | Es la medida estándar para embeddings; el score de 0 a 1 es fácil de explicar |
| **Top-k = 4** | El enunciado pide de 2 a 5. Con 4 caben varias secciones de una ficha sin meter ruido de otros jugadores |
| **Umbral `MIN_SCORE` = 0,60** | Se midió con preguntas reales (tabla de abajo): las del tema dan 0,72 o más y las de otro tema 0,58 o menos |
| **Dos filtros de abstención** | El umbral descarta lo que no es del tema. Para lo que sí es del tema pero no está en el corpus (la pregunta de Grimes da 0,65), Gemini tiene que decir que falta evidencia |
| **La API concentra todo** | Lo exige el enunciado. Además, la clave nunca llega al navegador |
| **Reindexar reemplaza** | Al indexar un archivo otra vez se borran sus chunks viejos, así no quedan duplicados |
| **Python 3.14, Windows** | Es lo que hay instalado en la computadora del equipo. Las versiones de `requirements.txt` se probaron ahí |

## Scores medidos (25 de noviembre de 2026)

| Pregunta | Mejor score | Resultado |
|---|---|---|
| ¿Cuánto mide Walker Kessler y cómo llegó a los Lakers? | 0,817 | Responde con citas |
| ¿Qué récord tiene Austin Reaves como no drafteado? | 0,775 | Responde con citas |
| ¿Qué le pasó a Bronny James en julio de 2023? | 0,774 | Responde con citas |
| ¿Qué dorsal usa Dončić y cuántos puntos promedió en 2025-26? | 0,761 | Responde con citas |
| ¿Quién es el entrenador de los Lakers? | 0,724 | Responde con citas |
| ¿Cuántos puntos promedia Quentin Grimes? | 0,650 | Se abstiene (filtro 2, Gemini) |
| ¿Quién ganó el Mundial de fútbol de 2022? | 0,575 | Se abstiene (filtro 1, score) |
| ¿Cuál es la receta del mole poblano? | 0,517 | Se abstiene (filtro 1, score) |

Si se cambia el corpus o el modelo de embeddings, hay que repetir esta
medición y ajustar `MIN_SCORE`.
