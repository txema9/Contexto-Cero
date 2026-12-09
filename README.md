# Contexto Cero

Proyecto Python para consultar una colección personal de apuntes Markdown con recuperación semántica y modelos locales. El alcance y las decisiones están en [la especificación](SPEC.md) y [el registro de decisiones](DECISIONS.md).

## Estado

Contexto Cero lee Markdown, conserva encabezados y líneas de origen, crea un índice SQLite incremental, recupera fragmentos por similitud coseno y usa Ollama local para embeddings y chat. La interfaz permite configurar la colección y los modelos, actualizar el índice y revisar las fuentes; el servicio se abstiene cuando no hay evidencia suficiente.

## Entorno previsto

- Windows y Python 3.12.
- Ollama local; modelos ligeros de respuesta y embeddings seleccionados para la RTX 3070 de 8 GB.
- Los dos modelos deben estar descargados en Ollama antes de indexar y consultar.

La colección ficticia de `examples/demo-notes` sirve para comprobar el flujo sin indexar apuntes personales.

## Instalación y ejecución

En PowerShell, desde la raíz del proyecto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
ollama pull qwen3.5:4b-q4_K_M
ollama pull qwen3-embedding:0.6b
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlit abre la interfaz en `http://127.0.0.1:8501`. En la barra lateral se puede indicar una carpeta Markdown y una ruta SQLite; ambas admiten rutas relativas a la raíz del proyecto o absolutas.

Pulsa **Comprobar Ollama y modelos** para verificar que el servidor local responde y que los tags configurados están instalados. La comprobación no carga los modelos ni indexa documentos. Si falta alguno, la interfaz muestra el comando `ollama pull` correspondiente para ejecutarlo en terminal.

Para actualizar el índice, pulsa **Actualizar índice**. Los archivos que no han cambiado no vuelven a generar embeddings. El índice predeterminado se guarda en `data/index.sqlite3` y no se sube a GitHub.

Al abrir una fuente, la interfaz indica la similitud coseno usada para ordenarla. Es una puntuación comparativa, no una probabilidad de que la respuesta sea correcta.

Las pruebas usan proveedores simulados, por lo que no requieren tener Ollama en ejecución:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Para medir la recuperación semántica con las preguntas de evaluación ficticias, inicia Ollama y ejecuta:

```powershell
.\.venv\Scripts\python.exe scripts\evaluate_retrieval.py
```

La evaluación utiliza los modelos locales y no llama al modelo de chat. Compara tamaños de fragmento de 600, 900 y 1200 caracteres, y umbrales de 0,15 a 0,55; informa `Recall@4` para preguntas con sección esperada y exactitud de abstención para preguntas fuera de tema.

## Privacidad y asistencia

El diseño previsto mantiene documentos e índice en el equipo y llama solo a Ollama local. La respuesta del modelo requerirá revisión de sus fuentes.

Este proyecto se está preparando con asistencia de IA. La implementación se incorporará en hitos y el propietario revisará el código y practicará su explicación antes de presentarlo.

## Licencia

El código de este proyecto se distribuye bajo la licencia [MIT](LICENSE). Las dependencias y los modelos de Ollama tienen licencias propias.

## Documentos

- [Brief original](Contexto_Cero_Python_IA.md)
- [Especificación](SPEC.md)
- [Decisiones](DECISIONS.md)
- [Seguimiento del desarrollo](DEVELOPMENT.md)
- [Manual técnico](docs/TECHNICAL_MANUAL.md)
