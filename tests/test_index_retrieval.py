import math
import sqlite3
from pathlib import Path

import pytest

from contexto_cero.chunking import SourceChunk
from contexto_cero.index import EmbeddedChunk, SQLiteVectorIndex
from contexto_cero.retrieval import cosine_similarity, search_similar


def embedded(relative_path: str, text: str, vector: tuple[float, ...]) -> EmbeddedChunk:
    return EmbeddedChunk(SourceChunk(text, relative_path, "Tema", 3), vector)


def test_index_replaces_persists_and_removes_documents(tmp_path: Path) -> None:
    database = tmp_path / "subfolder" / "index.sqlite3"
    index = SQLiteVectorIndex(database)
    index.replace_document("a.md", "hash-1", [embedded("a.md", "primero", (1.0, 0.0))])
    index.replace_document("b.md", "hash-2", [embedded("b.md", "segundo", (0.0, 1.0))])

    assert index.document_hash("a.md") == "hash-1"
    index.replace_document("a.md", "hash-3", [embedded("a.md", "actualizado", (1.0, 0.0))])
    reopened = SQLiteVectorIndex(database)
    assert reopened.document_hash("a.md") == "hash-3"
    assert [chunk.text for chunk in reopened.all_chunks()] == ["actualizado", "segundo"]

    assert reopened.remove_missing_documents({"a.md"}) == 1
    assert [chunk.relative_path for chunk in reopened.all_chunks()] == ["a.md"]


def test_replacement_is_atomic_when_a_chunk_conflicts(tmp_path: Path) -> None:
    index = SQLiteVectorIndex(tmp_path / "index.sqlite3")
    old_chunk = embedded("a.md", "estable", (1.0, 0.0))
    index.replace_document("a.md", "old-hash", [old_chunk])

    with pytest.raises(sqlite3.IntegrityError):
        index.replace_document("a.md", "new-hash", [old_chunk, old_chunk])

    assert index.document_hash("a.md") == "old-hash"
    assert [chunk.text for chunk in index.all_chunks()] == ["estable"]


def test_embedding_configuration_change_clears_stale_vectors(tmp_path: Path) -> None:
    index = SQLiteVectorIndex(tmp_path / "index.sqlite3")
    index.replace_document("a.md", "hash", [embedded("a.md", "texto", (1.0, 0.0))])

    assert index.prepare_for_embedding_configuration("embed-v1|size=900") is True
    assert index.embedding_configuration() == "embed-v1|size=900"
    assert index.all_chunks() == ()
    assert index.prepare_for_embedding_configuration("embed-v1|size=900") is False


def test_empty_path_set_removes_all_documents(tmp_path: Path) -> None:
    index = SQLiteVectorIndex(tmp_path / "index.sqlite3")
    index.replace_document("a.md", "hash", [embedded("a.md", "texto", (1.0, 0.0))])

    assert index.remove_missing_documents(()) == 1
    assert index.all_chunks() == ()


def test_similarity_orders_hits_and_applies_threshold_and_limit(tmp_path: Path) -> None:
    index = SQLiteVectorIndex(tmp_path / "index.sqlite3")
    index.replace_document(
        "notes.md",
        "hash",
        [
            embedded("notes.md", "igual", (1.0, 0.0)),
            embedded("notes.md", "cercano", (0.8, 0.6)),
            embedded("notes.md", "irrelevante", (0.0, 1.0)),
        ],
    )

    results = search_similar(index, (1.0, 0.0), limit=1, minimum_score=0.2)

    assert len(results) == 1
    assert results[0].chunk.text == "igual"
    assert results[0].score == pytest.approx(1.0)
    assert search_similar(index, (1.0, 0.0), minimum_score=0.9)[0].chunk.text == "igual"


def test_default_threshold_rejects_a_moderately_similar_chunk(tmp_path: Path) -> None:
    index = SQLiteVectorIndex(tmp_path / "index.sqlite3")
    index.replace_document(
        "notes.md",
        "hash",
        [embedded("notes.md", "coincidencia moderada", (0.4, math.sqrt(0.84)))],
    )

    assert search_similar(index, (1.0, 0.0)) == ()


def test_cosine_similarity_handles_zero_vectors_and_bad_inputs() -> None:
    assert cosine_similarity((0.0, 0.0), (1.0, 2.0)) == 0.0
    with pytest.raises(ValueError, match="misma dimensión"):
        cosine_similarity((1.0,), (1.0, 2.0))
    with pytest.raises(ValueError, match="finitos"):
        cosine_similarity((math.nan,), (1.0,))


def test_search_rejects_bad_limits_and_thresholds(tmp_path: Path) -> None:
    index = SQLiteVectorIndex(tmp_path / "index.sqlite3")

    with pytest.raises(ValueError, match="limit"):
        search_similar(index, (1.0,), limit=0)
    with pytest.raises(ValueError, match="minimum_score"):
        search_similar(index, (1.0,), minimum_score=math.nan)
