# 4. Estado, pendientes y cómo continuar

## Hecho y probado

- [x] API con `/health`, `/ingest` y `/query`, más `/sources` y el borrado de documentos.
- [x] Interfaz en Streamlit con dos pestañas:
    - **Preguntar:** chat con historial, citas y scores.
    - **Documentos:** subir e indexar archivos, ver los documentos indexados y borrarlos.
- [x] La interfaz avisa con un mensaje claro si la API está caída, si falta la clave o si el índice está vacío.
- [x] El corpus de 7 documentos está indexado: 25 chunks, cada uno con un vector de 3.072 dimensiones.
- [x] Probado con Gemini real: 5 preguntas respondidas con citas y 3 abstenciones correctas.
- [x] El índice se conserva en disco: un proceso nuevo lee los 25 chunks sin volver a indexar.
- [x] README con la instalación, cómo obtener la clave, el uso y las decisiones de diseño.
- [x] `PROPUESTA.md`, con la idea del proyecto y sus fuentes.
- [x] Reporte de una página redactado como documento en Claude: corpus, arquitectura con diagrama, troceado, abstención y resultados.
- [x] Revisión de seguridad: los archivos que se van a subir no contienen la clave. `.env`, `chroma/` y `venv/` están en `.gitignore`.
- [x] Revisión contra los requisitos del enunciado: se cumplen los 20 requisitos técnicos y los 7 criterios de aceptación.

## Entregables

- [x] **Capturas de pantalla** en `capturas/` (7 de diciembre de 2026, con `gemini-4-hydrogen`):
    1. `01_streamlit_respuesta_con_citas.jpg`: Walker Kessler, con "Fragmentos recuperados" desplegado (citas y scores).
    2. `02_api_docs_post_query.jpg`: la misma pregunta en http://localhost:8000/docs → `POST /query` → *Try it out*.
    3. `03_streamlit_abstencion.jpg`: el mole (filtro 1, score) y Quentin Grimes (filtro 2, Gemini).
- [x] **Reporte de una página** en `REPORTE.pdf`. El documento de Claude completo (con diagrama) ocupa 5 páginas en PDF, así que `REPORTE.pdf` es una versión compacta con el mismo contenido.
- [x] Los fragmentos en Streamlit se muestran como texto plano (antes el `#` del documento se veía como un título gigante).
- [x] **Subido a GitHub** (ver abajo).
- [x] PDF del corpus en `pdf/` (uno por documento y uno combinado).
- [x] La caja de preguntas se bloquea mientras la IA responde, para que no se pierdan preguntas.
- [x] **Prompt editable en Streamlit** (sugerencia del profesor, 2 de diciembre de 2026). Problema: al preguntar por puntos, la IA a veces daba datos de temporadas anteriores (p. ej. 2023-24) como si fueran actuales. El prompt por defecto fija la temporada 2026-27, obliga a decir de qué temporada es cada dato y a avisar si falta el de la actual. Se añade a las reglas fijas; no puede quitar las citas ni la abstención. El repo del profesor tiene un Streamlit en `Chatbot/app.py`, pero sin prompt de sistema que reutilizar.
- [x] Reintentos automáticos cuando Gemini responde 429 (cuota) o 503 (saturado), con un mensaje claro si persiste.

## Pendiente del prompt

- [ ] Comparar con Gemini real las respuestas con y sin el prompt. El 2 de diciembre no se pudo: la cuota gratuita de Gemini se agotó durante las pruebas. Preguntas sugeridas: "¿Cuántos puntos promedia Austin Reaves?" y "¿Cuántos puntos promedia Luka Dončić esta temporada?".
- [ ] Agregar al corpus estadísticas de la temporada 2026-27. El prompt evita que se mezclen temporadas, pero no puede dar datos que no están en los documentos.
- [ ] Opcional: verificar en Wikipedia los datos de 2026 más importantes, como los contratos y los récords.

## Situación de Git y GitHub

- El proyecto vive en su propio repositorio público:
  **github.com/Milosss-A200/asistente-rag-lakers** (creado el 2 de diciembre
  de 2026). Esa es la versión que cuenta.
- Se desarrolló primero dentro de una copia local del repositorio del
  profesor (`github.com/victoruccetina/inteligencia-artificial`, carpeta
  `proyecto_final/rag-app`).
- En la computadora no está instalado el Git normal. Se usa el que trae
  **GitHub Desktop**, o directamente la interfaz de GitHub Desktop para
  hacer commit y push.
- No se suben `.env` (la clave), `chroma/` (el índice, se regenera
  indexando) ni `venv/`.

## Cómo levantarlo otra vez (Windows)

Desde `proyecto_final\rag-app`, en dos terminales:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\venv\Scripts\Activate.ps1
streamlit run ui/streamlit_app.py
```

- No hace falta volver a indexar: los vectores siguen en `chroma/`.
- Si `chroma/` no existe (por ejemplo, en una copia recién clonada), entra a
  la pestaña **Documentos** y pulsa *Indexar la carpeta data/*.
- Si `venv/` no existe, sigue la sección "Puesta en marcha" del
  [README](../README.md).

## Cómo ampliarlo

- **Más jugadores:** agrega un `.md` por jugador en `data/`, con `# Nombre`
  como primera línea y las mismas secciones que las demás fichas. Después
  vuelve a indexar.
- **Otro equipo:** cambia los archivos de `data/`, actualiza el texto
  "equipo de basquetbol" en `app/generate.py` si hace falta, borra `chroma/`,
  vuelve a indexar y mide otra vez los scores para ajustar `MIN_SCORE`.
- **Ideas pendientes:**
    - Fichas para el resto de la plantilla.
    - Reportes de partidos.
    - Filtro por jugador en la interfaz (la API ya acepta `source`).
    - Docker Compose.

## Problemas que ya aparecieron

| Problema | Solución |
|---|---|
| PowerShell no deja activar el `venv` | `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process` |
| `git` no se reconoce como comando | Usar el Git de GitHub Desktop (ruta de arriba) o instalar Git con `winget install --id Git.Git -e` |
| `Invoke-RestMethod -Form` no existe | PowerShell 5.1 no tiene `-Form`. Usa `curl.exe`, `/docs` o la interfaz |
| La clave nueva empieza con `AQ.` en vez de `AIza` | Es el formato nuevo de Google; funciona igual |
