"""Interfaz Streamlit. Solo habla con la API FastAPI (sin acceder a Chroma ni a los proveedores de modelos).

Arranque (desde proyecto_final/rag-app):
    streamlit run ui/streamlit_app.py
"""

import os
import re
from pathlib import Path

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="Asistente de Los Angeles Lakers", page_icon="🏀", layout="wide")
st.html(Path(__file__).with_name("chat.css"))

SUGGESTED_QUESTIONS = (
    "¿Cómo van los Lakers esta temporada?",
    "¿Quién es el mayor asistidor de la temporada?",
    "¿Cuándo se fundaron los Lakers?",
    "¿Cuántos puntos anotaron en los últimos 4 partidos?",
)


# ---------- Llamadas a la API ----------


def api(method: str, path: str, **kwargs):
    """Devuelve (datos, error). El error es un texto listo para mostrar."""
    try:
        r = httpx.request(method, f"{API_URL}{path}", timeout=230, **kwargs)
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


def show_citations(citations: list[dict]):
    if not citations:
        return
    with st.expander(f"Fragmentos recuperados ({len(citations)})"):
        for c in citations:
            origin = c["source"] + (f", pág. {c['page']}" if c.get("page") else "")
            st.markdown(f"**[{c['id']}] {origin}** · score `{c['score']:.3f}`")
            st.caption(re.sub(r"(?<!\S)#{1,6}\s+", "", c["text"]))


# ---------- Barra lateral ----------

with st.sidebar:
    st.header("Estado")
    selected_model = None
    health, health_err = api("GET", "/health")
    if health_err:
        st.error(health_err)
    else:
        models = health.get("local_models", [])
        if models:
            default_model = health["gen_model"]
            if st.session_state.get("selected_local_model") not in models:
                st.session_state.selected_local_model = default_model if default_model in models else models[0]
            selected_model = st.selectbox(
                "Modelo de respuesta",
                models,
                key="selected_local_model",
                format_func=lambda model: model.removesuffix("-MLX-4bit"),
                help="El modelo elegido se carga al preguntar. El 4B puede tardar más.",
            )
        else:
            st.caption(f"Modelo de respuesta: `{health['gen_model']}`")
        if not health["chroma"]:
            st.error("ChromaDB no responde.")
        providers = {
            health.get("embed_provider", "google"),
            health.get("gen_provider", "google"),
        }
        if "google" in providers and not health["api_key"]:
            st.error("Falta GOOGLE_API_KEY en el archivo .env de la API.")
        if "openrouter" in providers and not health.get("openrouter_api_key"):
            st.error("Falta OPENROUTER_API_KEY en el archivo .env de la API.")
        st.metric("Chunks indexados", health["chunks"])
        st.caption(f"Embeddings: `{health['embed_model']}`")

        if health.get("gen_fallback"):
            st.caption(f"Respaldo: `{health['gen_fallback']}`")

    st.header("Búsqueda")
    top_k = st.slider(
        "Fragmentos a recuperar (top-k)", 1, 10, 4,
        help="Los modelos locales redactan con hasta cuatro fragmentos para reducir la espera.",
    )
    sources, _ = api("GET", "/sources") if not health_err else (None, None)
    options = ["Todos los documentos"] + [s["source"] for s in sources or []]
    source_filter = st.selectbox("Buscar en", options)
    if st.button("Nuevo chat"):
        st.session_state.history = []

    prompt_info, _ = api("GET", "/prompt") if not health_err else (None, None)
    if prompt_info:
        if "full_system_prompt" not in st.session_state:
            legacy = st.session_state.get("system_prompt")
            if legacy is None or legacy == prompt_info["default"]:
                st.session_state.full_system_prompt = prompt_info["full_default"]
            else:
                st.session_state.full_system_prompt = f"{prompt_info['rules']}\n\n{legacy}".strip()
        if st.button("Restaurar prompt por defecto"):
            st.session_state.full_system_prompt = prompt_info["full_default"]
        st.text_area(
            "System prompt",
            key="full_system_prompt",
            height=320,
            max_chars=prompt_info["full_max_chars"],
            help="Edita las instrucciones que recibe el modelo. Un campo vacío usa el texto por defecto.",
        )
    else:
        st.caption("No se pudo leer el prompt (¿API caída?).")


with st.container(key="lakers_shell"):
    tab_chat, tab_docs = st.tabs(["Chat", "Documentos"])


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
                if item.get("local_model"):
                    st.caption(item["local_model"].removesuffix("-MLX-4bit"))
                show_citations(item["citations"])

    # La pregunta en curso se guarda en session_state antes de llamar a la API.
    # Así, si Streamlit vuelve a ejecutar el script a mitad de la respuesta
    # (por ejemplo al mover el slider), la pregunta no se pierde: se retoma.
    pending = st.session_state.get("pending")

    suggested_question = None
    if not st.session_state.history and not pending:
        with st.container(key="lakers_welcome"):
            st.html(
                '<div class="lakers-basketballs" aria-hidden="true">'
                '<span>🏀</span><span>🏀</span><span>🏀</span></div>'
            )
            st.title("¿Qué quieres saber de los Lakers?", anchor=False)
        if health and health["chunks"]:
            with st.container(key="lakers_suggestions"):
                for start in range(0, len(SUGGESTED_QUESTIONS), 2):
                    for column, suggestion in zip(st.columns(2), SUGGESTED_QUESTIONS[start:start + 2]):
                        if column.button(suggestion, width="stretch"):
                            suggested_question = suggestion

    typed_question = st.chat_input(
        "Espera a que termine la respuesta…" if pending else "Escribe tu pregunta",
        disabled=bool(pending),
    )
    question = suggested_question if suggested_question is not None else typed_question
    if question is not None and not pending:
        if not question.strip():
            st.warning("Escribe una pregunta.")
        else:
            body = {"question": question, "top_k": top_k}
            if selected_model:
                body["local_model"] = selected_model
            if source_filter != "Todos los documentos":
                body["source"] = source_filter
            if "full_system_prompt" in st.session_state:
                body["full_system_prompt"] = st.session_state.full_system_prompt
            st.session_state.pending = body
            st.rerun()  # vuelve a dibujar la página con la caja bloqueada

    if pending:
        with st.chat_message("user"):
            st.write(pending["question"])
        with st.chat_message("assistant"):
            with st.spinner("Consultando los documentos…"):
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
        "Documentos de los Lakers y sus jugadores (.txt, .md, .pdf)",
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
