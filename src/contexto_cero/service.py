"""Coordina la carga, indexación y consulta sin conocer detalles de la UI."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from contexto_cero.chunking import SourceChunk, split_markdown_document
from contexto_cero.index import EmbeddedChunk, SQLiteVectorIndex
from contexto_cero.markdown import IngestionError, load_markdown_collection
from contexto_cero.provider import OllamaProvider
from contexto_cero.retrieval import SearchResult, search_similar

_NO_EVIDENCE = "No encontré información suficiente en la colección para responder con confianza."
_EMPTY_INDEX = "El índice está vacío. Actualízalo después de elegir una carpeta con Markdown."


@dataclass(frozen=True)
class IndexSummary:
    documents_read: int
    documents_updated: int
    chunks_indexed: int
    documents_removed: int
    errors: tuple[IngestionError, ...]


@dataclass(frozen=True)
class AnswerResult:
    answer: str
    sources: tuple[SearchResult, ...]
    abstained: bool


class ContextoCeroService:
    def __init__(
        self,
        collection_path: str | Path,
        database_path: str | Path,
        provider: OllamaProvider,
        *,
        chunk_size: int = 900,
        overlap: int = 120,
        top_k: int = 4,
        minimum_score: float = 0.25,
    ) -> None:
        if chunk_size < 1:
            raise ValueError("chunk_size debe ser mayor que cero")
        if overlap < 0 or overlap >= chunk_size:
            raise ValueError("overlap debe ser mayor o igual a cero y menor que chunk_size")
        if top_k < 1:
            raise ValueError("top_k debe ser mayor que cero")
        if not -1.0 <= minimum_score <= 1.0:
            raise ValueError("minimum_score debe estar entre -1 y 1")

        self.collection_path = Path(collection_path)
        self.index = SQLiteVectorIndex(database_path)
        self.provider = provider
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.top_k = top_k
        self.minimum_score = minimum_score

    def refresh_index(self) -> IndexSummary:
        collection = load_markdown_collection(self.collection_path)
        active_paths = {document.relative_path for document in collection.documents}
        # Si una lectura falla, conserva la versión previa hasta que el archivo vuelva a ser legible.
        active_paths.update(error.relative_path for error in collection.errors)

        configuration = self._embedding_configuration()
        previous_configuration = self.index.embedding_configuration()
        changed_configuration = previous_configuration != configuration
        existing_chunks = self.index.all_chunks()

        # No invalida un índice usable si falta un archivo durante un cambio de modelo.
        if changed_configuration and previous_configuration and collection.errors:
            return IndexSummary(
                documents_read=len(collection.documents),
                documents_updated=0,
                chunks_indexed=len(existing_chunks),
                documents_removed=0,
                errors=collection.errors,
            )

        pending_updates: list[tuple[str, str, tuple[EmbeddedChunk, ...]]] = []
        for document in collection.documents:
            content_hash = hashlib.sha256(document.content.encode("utf-8")).hexdigest()
            if (
                not changed_configuration
                and self.index.document_hash(document.relative_path) == content_hash
            ):
                continue

            chunks = split_markdown_document(
                document,
                chunk_size=self.chunk_size,
                overlap=self.overlap,
            )
            vectors = self.provider.embed(tuple(_embedding_text(chunk) for chunk in chunks))
            if len(vectors) != len(chunks):
                raise ValueError("El modelo devolvió una cantidad de vectores distinta a la de fragmentos.")
            embedded = tuple(
                EmbeddedChunk(chunk, vector)
                for chunk, vector in zip(chunks, vectors, strict=True)
            )
            pending_updates.append((document.relative_path, content_hash, embedded))

        # Primero calcula los embeddings; así, un fallo del proveedor no borra el índice anterior.
        if changed_configuration:
            self.index.prepare_for_embedding_configuration(configuration)
        for relative_path, content_hash, chunks in pending_updates:
            self.index.replace_document(relative_path, content_hash, chunks)

        removed_count = self.index.remove_missing_documents(active_paths)
        return IndexSummary(
            documents_read=len(collection.documents),
            documents_updated=len(pending_updates),
            chunks_indexed=len(self.index.all_chunks()),
            documents_removed=removed_count,
            errors=collection.errors,
        )

    def answer(self, question: str) -> AnswerResult:
        clean_question = question.strip()
        if not clean_question:
            raise ValueError("Escribe una pregunta antes de buscar.")

        if not self.index.all_chunks():
            return AnswerResult(_EMPTY_INDEX, (), True)
        sources = self._retrieve(clean_question)
        if not sources:
            return AnswerResult(_NO_EVIDENCE, (), True)

        answer = self.provider.answer(clean_question, sources).strip()
        return AnswerResult(answer or _NO_EVIDENCE, sources, not bool(answer))

    def retrieve(self, question: str) -> tuple[SearchResult, ...]:
        """Devuelve las fuentes sin llamar al modelo de generación; útil para evaluar la búsqueda."""

        clean_question = question.strip()
        if not clean_question:
            raise ValueError("Escribe una pregunta antes de buscar.")
        if not self.index.all_chunks():
            return ()
        return self._retrieve(clean_question)

    def _retrieve(self, clean_question: str) -> tuple[SearchResult, ...]:
        if self.index.embedding_configuration() != self._embedding_configuration():
            raise ValueError(
                "Cambió el modelo de embeddings o el tamaño de fragmento. "
                "Actualiza el índice antes de preguntar."
            )
        query_text = (
            "Instruct: Given a question, retrieve relevant passages from the user's Markdown notes.\n"
            f"Query: {clean_question}"
        )
        query_vectors = self.provider.embed((query_text,))
        if len(query_vectors) != 1:
            raise ValueError("El modelo no devolvió un embedding para la pregunta.")

        return search_similar(
            self.index,
            query_vectors[0],
            limit=self.top_k,
            minimum_score=self.minimum_score,
        )

    def _embedding_configuration(self) -> str:
        return f"{self.provider.embedding_model}|chunk_size={self.chunk_size}|overlap={self.overlap}"


def _embedding_text(chunk: SourceChunk) -> str:
    if not chunk.heading:
        return chunk.text
    return f"Sección: {chunk.heading}\n{chunk.text}"
