"""Interfaz Streamlit. Solo habla con la API FastAPI (nunca con Chroma ni con Google AI).

Arranque (desde proyecto_final/rag-app):
    streamlit run ui/streamlit_app.py
"""

import html
import os

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="RAG de jugadores", page_icon="🏀", layout="wide")


# ---------- Llamadas a la API ----------


def api(method: str, path: str, **kwargs):
    """Devuelve (datos, error). El error es un texto listo para mostrar."""
    try:
        r = httpx.request(method, f"{API_URL}{path}", timeout=120, **kwargs)
    except httpx.ConnectError:
        return None, f"No se puede conectar con la API en {API_URL}. ¿Está corriendo `uvicorn app.main:app --port 8000`?"
    except httpx.TimeoutException:
        return None, "La API tardó demasiado en responder."
    if r.is_success:
        return r.json(), None
    try:
        detail = r.json().get("detail", r.text)
    except ValueError:
        detail = r.text
    return None, f"Error {r.status_code}: {detail}"


def show_plain(text: str):
    """Muestra el fragmento tal cual, sin interpretar su Markdown (títulos, citas, enlaces)."""
    safe = html.escape(text).replace("\n", "<br>")
    st.markdown(
        f'<div style="font-size:0.85rem;opacity:0.75;line-height:1.45">{safe}</div>',
        unsafe_allow_html=True,
    )


def show_citations(citations: list[dict]):
    if not citations:
        return
    with st.expander(f"Fragmentos recuperados ({len(citations)})"):
        for c in citations:
            origin = c["source"] + (f", pág. {c['page']}" if c.get("page") else "")
            st.markdown(f"**[{c['id']}] {origin}** · score `{c['score']:.3f}`")
            show_plain(c["text"])


# ---------- Barra lateral ----------

with st.sidebar:
    st.header("Estado")
    health, health_err = api("GET", "/health")
    if health_err:
        st.error(health_err)
    else:
        st.success("API conectada")
        if not health["chroma"]:
            st.error("ChromaDB no responde.")
        if not health["api_key"]:
            st.error("La API no tiene GOOGLE_API_KEY. Ponla en el archivo .env y reinicia la API.")
        st.metric("Chunks indexados", health["chunks"])
        st.caption(f"Embeddings: `{health['embed_model']}`  \nGeneración: `{health['gen_model']}`")

    st.header("Búsqueda")
    top_k = st.slider("Fragmentos a recuperar (top-k)", 1, 10, 4)
    sources, _ = api("GET", "/sources") if not health_err else (None, None)
    options = ["Todos los documentos"] + [s["source"] for s in sources or []]
    source_filter = st.selectbox("Buscar en", options)
    if st.button("Borrar historial"):
        st.session_state.history = []

    st.header("Prompt del asistente")
    prompt_info, _ = api("GET", "/prompt") if not health_err else (None, None)
    if prompt_info:
        st.session_state.setdefault("system_prompt", prompt_info["default"])
        if st.button("Restaurar prompt por defecto"):
            st.session_state.system_prompt = prompt_info["default"]
        st.text_area(
            "Instrucciones extra para Gemini",
            key="system_prompt",
            height=220,
            max_chars=prompt_info["max_chars"],
            help="Se añaden a las reglas fijas; no pueden quitar las citas ni la abstención. "
            "Déjalo vacío para usar solo las reglas fijas.",
        )
        with st.expander("Ver reglas fijas (no editables)"):
            st.code(prompt_info["rules"], language=None)
    else:
        st.caption("No se pudo leer el prompt (¿API caída?).")


st.title("🏀 Pregunta por los jugadores del equipo")
tab_chat, tab_docs = st.tabs(["Preguntar", "Documentos"])


# ---------- Preguntar ----------

with tab_chat:
    st.session_state.setdefault("history", [])

    if health and health["chunks"] == 0:
        st.info("El índice está vacío. Ve a la pestaña **Documentos** e indexa el corpus.")

    for item in st.session_state.history:
        with st.chat_message("user"):
            st.write(item["question"])
        with st.chat_message("assistant"):
            if item.get("error"):
                st.error(item["error"])
            else:
                if item["abstained"]:
                    st.warning(item["answer"])
                else:
                    st.markdown(item["answer"])
                show_citations(item["citations"])

    # La pregunta en curso se guarda en session_state antes de llamar a la API.
    # Así, si Streamlit vuelve a ejecutar el script a mitad de la respuesta
    # (por ejemplo al mover el slider), la pregunta no se pierde: se retoma.
    pending = st.session_state.get("pending")

    question = st.chat_input(
        "Espera a que termine la respuesta…" if pending
        else "Ej.: ¿Cuántos puntos por partido promedió el base la temporada pasada?",
        disabled=bool(pending),
    )
    if question is not None and not pending:
        if not question.strip():
            st.warning("Escribe una pregunta.")
        else:
            body = {"question": question, "top_k": top_k}
            if source_filter != "Todos los documentos":
                body["source"] = source_filter
            if "system_prompt" in st.session_state:
                body["system_prompt"] = st.session_state.system_prompt
            st.session_state.pending = body
            st.rerun()  # vuelve a dibujar la página con la caja bloqueada

    if pending:
        with st.chat_message("user"):
            st.write(pending["question"])
        with st.chat_message("assistant"):
            with st.spinner("Buscando en los documentos…"):
                data, err = api("POST", "/query", json=pending)
        entry = {"question": pending["question"]}
        if err:
            entry["error"] = err
        else:
            entry.update(data)
        st.session_state.history.append(entry)
        st.session_state.pending = None
        st.rerun()


# ---------- Documentos ----------

with tab_docs:
    st.subheader("Subir documentos")
    uploads = st.file_uploader(
        "Fichas o biografías de jugadores (.txt, .md, .pdf)",
        type=["txt", "md", "pdf"],
        accept_multiple_files=True,
    )
    col1, col2 = st.columns(2)
    if col1.button("Indexar archivos subidos", disabled=not uploads):
        files = [("files", (f.name, f.getvalue(), f.type or "text/plain")) for f in uploads]
        with st.spinner("Troceando, calculando embeddings y guardando en Chroma…"):
            data, err = api("POST", "/ingest", files=files)
        if err:
            st.error(err)
        else:
            st.success(f"Indexados {data['documents']} documentos en {data['chunks']} chunks.")
            for s in data["skipped"]:
                st.warning(f"Omitido: {s}")
    if col2.button("Indexar la carpeta data/ del proyecto"):
        with st.spinner("Indexando data/…"):
            data, err = api("POST", "/ingest", data={"paths": ["*"]})
        if err:
            st.error(err)
        else:
            st.success(f"Indexados {data['documents']} documentos en {data['chunks']} chunks.")
            for s in data["skipped"]:
                st.warning(f"Omitido: {s}")

    st.subheader("Documentos indexados")
    if sources is None:
        st.caption("No se pudo leer la lista (¿API caída?).")
    elif not sources:
        st.caption("Todavía no hay documentos.")
    else:
        for s in sources:
            c1, c2, c3 = st.columns([4, 1, 1])
            c1.write(f"**{s['title'] or s['source']}**  \n`{s['source']}`")
            c2.write(f"{s['chunks']} chunks")
            if c3.button("Borrar", key=f"del-{s['source']}"):
                _, err = api("DELETE", f"/sources/{s['source']}")
                if err:
                    st.error(err)
                else:
                    st.rerun()
