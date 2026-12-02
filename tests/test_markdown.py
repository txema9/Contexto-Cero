from pathlib import Path

import pytest

from contexto_cero.markdown import CollectionError, load_markdown_collection


def test_loads_markdown_and_respects_hidden_and_ignore_paths(tmp_path: Path) -> None:
    (tmp_path / "notes.md").write_text("# Apuntes\n", encoding="utf-8")
    (tmp_path / "skip.md").write_text("ignorado", encoding="utf-8")
    (tmp_path / "manual.txt").write_text("no es Markdown", encoding="utf-8")
    hidden = tmp_path / ".privado"
    hidden.mkdir()
    (hidden / "secreto.md").write_text("no se carga", encoding="utf-8")
    (tmp_path / ".contextoceroignore").write_text("skip.md\n", encoding="utf-8")

    result = load_markdown_collection(tmp_path)

    assert [document.relative_path for document in result.documents] == ["notes.md"]
    assert result.documents[0].content == "# Apuntes\n"
    assert result.errors == ()


def test_reports_invalid_utf8_without_aborting_collection(tmp_path: Path) -> None:
    (tmp_path / "good.md").write_text("válido", encoding="utf-8")
    (tmp_path / "broken.md").write_bytes(b"\xff\xfe no es utf-8")

    result = load_markdown_collection(tmp_path)

    assert [document.relative_path for document in result.documents] == ["good.md"]
    assert result.errors[0].relative_path == "broken.md"
    assert "UTF-8" in result.errors[0].message


def test_rejects_missing_or_non_directory_collection(tmp_path: Path) -> None:
    with pytest.raises(CollectionError, match="No se puede abrir"):
        load_markdown_collection(tmp_path / "missing")

    file_path = tmp_path / "notes.md"
    file_path.write_text("apuntes", encoding="utf-8")
    with pytest.raises(CollectionError, match="no es una carpeta"):
        load_markdown_collection(file_path)
