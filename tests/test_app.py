from pathlib import Path

from streamlit.testing.v1 import AppTest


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
