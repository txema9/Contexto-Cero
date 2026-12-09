from pathlib import Path

from streamlit.testing.v1 import AppTest

from app import _source_label
from contexto_cero.index import IndexedChunk
from contexto_cero.retrieval import SearchResult


def test_source_label_shows_cosine_score_as_a_display_value() -> None:
    chunk = IndexedChunk(
        "chunk-id", "tema.md", "Interfaces", 7, "Texto de evidencia", (1.0, 0.0)
    )

    label = _source_label(1, SearchResult(chunk, 0.78))

    assert label == "[S1] tema.md · Interfaces · línea 7 · similitud coseno 0.78"


def test_app_renders_without_starting_ollama(tmp_path: Path) -> None:
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=10)

    app.run()
    app.text_input[2].set_value(str(tmp_path / "index.sqlite3")).run()

    assert not app.exception
    assert app.title[0].value == "Contexto Cero"
    assert "Fragmentos indexados: 0" in [caption.value for caption in app.caption]
    buttons = {button.label: button for button in app.button}
    assert "Comprobar Ollama y modelos" in buttons
    assert "Actualizar índice" in buttons
    assert buttons["Consultar"].disabled
