from pathlib import Path

import pytest

from contexto_cero.retrieval import SearchResult
from contexto_cero.service import ContextoCeroService


class FakeProvider:
    embedding_model = "fake-embed-v1"

    def __init__(self) -> None:
        self.embed_calls: list[tuple[str, ...]] = []
        self.answer_calls: list[tuple[str, tuple[SearchResult, ...]]] = []
        self.fail_embeddings = False
        self.empty_answer = False

    def embed(self, texts: tuple[str, ...]) -> tuple[tuple[float, float], ...]:
        self.embed_calls.append(texts)
        if self.fail_embeddings:
            raise RuntimeError("fallo simulado del proveedor")
        return tuple(
            (0.0, 1.0) if "Marte" in text else (1.0, 0.0)
            for text in texts
        )

    def answer(self, question: str, sources: tuple[SearchResult, ...]) -> str:
        self.answer_calls.append((question, tuple(sources)))
        return "" if self.empty_answer else "Una interfaz describe operaciones [S1]."


def _write_note(folder: Path, text: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "interfaces.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_refresh_is_incremental_and_preserves_a_file_with_read_errors(tmp_path: Path) -> None:
    notes = tmp_path / "notes"
    note = _write_note(notes, "# Interfaces\n\nUna interfaz describe operaciones.")
    provider = FakeProvider()
    service = ContextoCeroService(notes, tmp_path / "data" / "index.sqlite3", provider)  # type: ignore[arg-type]

    first = service.refresh_index()
    second = service.refresh_index()
    assert first.documents_updated == 1
    assert first.chunks_indexed == 1
    assert second.documents_updated == 0
    assert len(provider.embed_calls) == 1

    note.write_text("# Interfaces\n\nUna interfaz define un contrato.", encoding="utf-8")
    changed = service.refresh_index()
    assert changed.documents_updated == 1
    assert service.index.document_hash("interfaces.md") is not None

    note.write_bytes(b"\xff invalid utf8")
    failed_read = service.refresh_index()
    assert len(failed_read.errors) == 1
    assert failed_read.chunks_indexed == 1


def test_answer_uses_retrieval_and_abstains_without_sources_or_index(tmp_path: Path) -> None:
    notes = tmp_path / "notes"
    _write_note(notes, "# Interfaces\n\nUna interfaz describe operaciones.")
    provider = FakeProvider()
    service = ContextoCeroService(notes, tmp_path / "data" / "index.sqlite3", provider)  # type: ignore[arg-type]
    service.refresh_index()

    retrieved = service.retrieve("¿Qué describe una interfaz?")
    assert retrieved[0].chunk.heading == "Interfaces"
    assert provider.answer_calls == []
    assert service.retrieve("¿Quién descubrió Marte?") == ()
    assert provider.answer_calls == []

    supported = service.answer("¿Qué describe una interfaz?")
    assert not supported.abstained
    assert supported.sources[0].chunk.relative_path == "interfaces.md"
    assert supported.sources[0].chunk.heading == "Interfaces"
    assert provider.answer_calls[0][0] == "¿Qué describe una interfaz?"

    unsupported = service.answer("¿Qué dice el apunte sobre Marte?")
    assert unsupported.abstained
    assert not unsupported.sources
    assert len(provider.answer_calls) == 1

    empty_service = ContextoCeroService(
        tmp_path / "empty", tmp_path / "data" / "empty.sqlite3", provider  # type: ignore[arg-type]
    )
    empty_answer = empty_service.answer("¿Qué contiene?")
    assert empty_answer.abstained
    assert not empty_answer.sources


def test_embedding_configuration_change_rebuilds_every_document(tmp_path: Path) -> None:
    notes = tmp_path / "notes"
    _write_note(notes, "# Interfaces\n\nUna interfaz describe operaciones.")
    provider = FakeProvider()
    service = ContextoCeroService(notes, tmp_path / "index.sqlite3", provider)  # type: ignore[arg-type]
    assert service.refresh_index().documents_updated == 1

    provider.embedding_model = "fake-embed-v2"
    assert service.refresh_index().documents_updated == 1
    assert service.index.embedding_configuration() == "fake-embed-v2|chunk_size=900|overlap=120"


def test_provider_failure_during_rebuild_keeps_previous_index(tmp_path: Path) -> None:
    notes = tmp_path / "notes"
    _write_note(notes, "# Interfaces\n\nUna interfaz describe operaciones.")
    provider = FakeProvider()
    service = ContextoCeroService(notes, tmp_path / "index.sqlite3", provider)  # type: ignore[arg-type]
    service.refresh_index()
    old_chunks = service.index.all_chunks()
    old_configuration = service.index.embedding_configuration()

    provider.embedding_model = "fake-embed-v2"
    provider.fail_embeddings = True
    with pytest.raises(RuntimeError, match="fallo simulado"):
        service.refresh_index()

    assert service.index.embedding_configuration() == old_configuration
    assert service.index.all_chunks() == old_chunks


def test_model_change_with_unreadable_document_defers_rebuild(tmp_path: Path) -> None:
    notes = tmp_path / "notes"
    note = _write_note(notes, "# Interfaces\n\nUna interfaz describe operaciones.")
    provider = FakeProvider()
    service = ContextoCeroService(notes, tmp_path / "index.sqlite3", provider)  # type: ignore[arg-type]
    service.refresh_index()
    old_configuration = service.index.embedding_configuration()
    old_chunks = service.index.all_chunks()

    provider.embedding_model = "fake-embed-v2"
    note.write_bytes(b"\xff invalid utf8")
    result = service.refresh_index()

    assert result.documents_updated == 0
    assert result.errors
    assert service.index.embedding_configuration() == old_configuration
    assert service.index.all_chunks() == old_chunks


def test_rejects_empty_question_and_invalid_search_configuration(tmp_path: Path) -> None:
    provider = FakeProvider()
    with pytest.raises(ValueError, match="chunk_size"):
        ContextoCeroService(tmp_path, tmp_path / "index.sqlite3", provider, chunk_size=0)  # type: ignore[arg-type]

    _write_note(tmp_path / "notes", "# Interfaces\n\nUna interfaz describe operaciones.")
    service = ContextoCeroService(tmp_path / "notes", tmp_path / "index.sqlite3", provider)  # type: ignore[arg-type]
    service.refresh_index()
    with pytest.raises(ValueError, match="Escribe una pregunta"):
        service.answer("  ")
