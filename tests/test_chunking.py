from pathlib import Path

import pytest

from contexto_cero.chunking import split_markdown_document
from contexto_cero.markdown import MarkdownDocument


def make_document(content: str) -> MarkdownDocument:
    return MarkdownDocument(Path("notes.md"), "notes.md", content)


def test_keeps_heading_path_and_source_line() -> None:
    document = make_document("# Programación\n## Interfaces\n\nUna interfaz declara operaciones.")

    chunks = split_markdown_document(document)

    assert len(chunks) == 1
    assert chunks[0].heading == "Programación > Interfaces"
    assert chunks[0].start_line == 4
    assert chunks[0].relative_path == "notes.md"


def test_splits_long_sections_and_keeps_each_chunk_within_limit() -> None:
    content = "# Tema\n\n" + ("palabra " * 180)

    chunks = split_markdown_document(make_document(content), chunk_size=100, overlap=20)

    assert len(chunks) > 2
    assert all(len(chunk.text) <= 100 for chunk in chunks)
    assert all(chunk.heading == "Tema" for chunk in chunks)
    assert all(chunk.start_line == 3 for chunk in chunks)


def test_headings_in_code_fence_do_not_change_section() -> None:
    document = make_document(
        "# Real\n\n````md\n## Ejemplo\n```\n# Sigue dentro del bloque\n````\ntexto final"
    )

    chunks = split_markdown_document(document)

    assert len(chunks) == 1
    assert chunks[0].heading == "Real"
    assert "## Ejemplo" in chunks[0].text
    assert "# Sigue dentro del bloque" in chunks[0].text


def test_rejects_invalid_chunk_sizes() -> None:
    document = make_document("contenido")

    with pytest.raises(ValueError, match="chunk_size"):
        split_markdown_document(document, chunk_size=0)
    with pytest.raises(ValueError, match="overlap"):
        split_markdown_document(document, chunk_size=10, overlap=10)
