"""Interfaz local de Streamlit para Contexto Cero."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import streamlit as st

from contexto_cero.markdown import CollectionError
from contexto_cero.provider import (
    DEFAULT_CHAT_MODEL,
    DEFAULT_EMBEDDING_MODEL,
    ModelProviderError,
    OllamaProvider,
)
from contexto_cero.retrieval import SearchResult
from contexto_cero.service import AnswerResult, ContextoCeroService

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_COLLECTION = PROJECT_ROOT / "examples" / "demo-notes"
DEFAULT_INDEX = PROJECT_ROOT / "data" / "index.sqlite3"


@st.cache_resource
def _provider(chat_model: str, embedding_model: str, context_length: int) -> OllamaProvider:
    # El proveedor valida que solo se le pase una dirección local de Ollama.
    return OllamaProvider(
        chat_model=chat_model,
        embedding_model=embedding_model,
        context_length=context_length,
    )


def _resolve_path(value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (PROJECT_ROOT / path).resolve()


def _build_service(
    collection_path: str,
    index_path: str,
    chat_model: str,
    embedding_model: str,
    context_length: int,
) -> ContextoCeroService:
    return ContextoCeroService(
        _resolve_path(collection_path),
        _resolve_path(index_path),
        _provider(chat_model, embedding_model, context_length),
    )


def _show_answer(result: AnswerResult) -> None:
    st.subheader("Respuesta")
    if result.abstained:
        st.info(result.answer)
    else:
        st.text(result.answer)
        st.caption(
            "Respuesta generada por el modelo local. Revisa las fuentes: la recuperación no garantiza que sea correcta."
        )

    if result.sources:
        st.subheader("Fuentes recuperadas")
        st.caption(
            "La similitud coseno ayuda a ordenar los fragmentos; no es una probabilidad de acierto."
        )
        for position, source in enumerate(result.sources, start=1):
            label = _source_label(position, source)
            with st.expander(label):
                # st.text muestra el fragmento como texto y no interpreta HTML del documento.
                st.text(source.chunk.text)


def _source_label(position: int, source: SearchResult) -> str:
    section = f" · {source.chunk.heading}" if source.chunk.heading else ""
    return (
        f"[S{position}] {source.chunk.relative_path}{section} "
        f"· línea {source.chunk.start_line} · similitud coseno {source.score:.2f}"
    )


def main() -> None:
    st.set_page_config(page_title="Contexto Cero", page_icon="📚", layout="wide")
    st.title("Contexto Cero")
    st.caption("Consulta tus apuntes Markdown con modelos que se ejecutan en este equipo.")
    st.info(
        "La respuesta la genera un modelo y puede equivocarse. Comprueba los fragmentos citados; "
        "las fuentes permiten revisar el contexto, no verifican la respuesta por sí solas."
    )

    with st.sidebar:
        st.header("Colección")
        collection_path = st.text_input("Carpeta Markdown", str(DEFAULT_COLLECTION))
        index_path = st.text_input("Archivo del índice", str(DEFAULT_INDEX))
        st.caption("Se admiten rutas absolutas y rutas relativas a la carpeta del proyecto.")

        st.header("Modelos locales")
        chat_model = st.text_input("Modelo de respuesta", DEFAULT_CHAT_MODEL)
        embedding_model = st.text_input("Modelo de embeddings", DEFAULT_EMBEDDING_MODEL)
        context_length = st.select_slider(
            "Contexto máximo del modelo",
            options=(2048, 4096, 6144, 8192),
            value=4096,
        )
        check_ollama = st.button("Comprobar Ollama y modelos", use_container_width=True)
        update_index = st.button("Actualizar índice", type="primary", use_container_width=True)

    if check_ollama:
        required_models = {chat_model.strip(), embedding_model.strip()}
        if "" in required_models:
            st.warning("Indica los dos tags de modelo antes de comprobar Ollama.")
        else:
            try:
                with st.spinner("Comprobando Ollama local…"):
                    installed_models = set(
                        _provider(chat_model, embedding_model, context_length).list_models()
                    )
                missing_models = sorted(required_models - installed_models)
                if missing_models:
                    missing_list = ", ".join(f"`{model}`" for model in missing_models)
                    pull_commands = ", ".join(
                        f"`ollama pull {model}`" for model in missing_models
                    )
                    st.warning(
                        f"Ollama responde, pero faltan modelos: {missing_list}. "
                        f"Instálalos con: {pull_commands}."
                    )
                else:
                    st.success("Ollama responde y los modelos configurados están instalados.")
            except ModelProviderError as error:
                st.error(str(error))

    try:
        service = _build_service(
            collection_path,
            index_path,
            chat_model,
            embedding_model,
            context_length,
        )
        indexed_chunk_count = len(service.index.all_chunks())
    except (OSError, sqlite3.Error, ValueError) as error:
        st.error(f"No se pudo abrir el índice: {error}")
        return

    result_configuration = (
        collection_path,
        index_path,
        chat_model,
        embedding_model,
        context_length,
    )

    if update_index:
        try:
            with st.spinner("Leyendo Markdown y actualizando el índice local…"):
                summary = service.refresh_index()
            st.success(
                f"Índice actualizado: {summary.documents_read} documentos, "
                f"{summary.chunks_indexed} fragmentos; "
                f"{summary.documents_updated} documentos procesados."
            )
            for error in summary.errors:
                st.warning(f"{error.relative_path}: {error.message}")
            indexed_chunk_count = summary.chunks_indexed
        except (CollectionError, ModelProviderError, OSError, sqlite3.Error, ValueError) as error:
            st.error(str(error))

    st.caption(f"Fragmentos indexados: {indexed_chunk_count}")
    st.header("Pregunta")
    with st.form("question_form", clear_on_submit=False):
        question = st.text_input(
            "Pregunta sobre la colección",
            placeholder="¿Qué diferencia hay entre una interfaz y una clase abstracta?",
        )
        submit_question = st.form_submit_button(
            "Consultar",
            disabled=indexed_chunk_count == 0,
            use_container_width=True,
        )

    if indexed_chunk_count == 0:
        st.warning("Actualiza el índice para poder consultar los documentos.")

    if submit_question:
        st.session_state.pop("last_result", None)
        try:
            with st.spinner("Buscando fragmentos y generando la respuesta…"):
                st.session_state["last_result"] = service.answer(question)
                st.session_state["last_result_configuration"] = result_configuration
        except (ModelProviderError, OSError, sqlite3.Error, ValueError) as error:
            st.error(str(error))

    last_result = st.session_state.get("last_result")
    if (
        isinstance(last_result, AnswerResult)
        and st.session_state.get("last_result_configuration") == result_configuration
    ):
        _show_answer(last_result)


if __name__ == "__main__":
    main()
