# Contexto Cero

Aplicación local para consultar apuntes Markdown en lenguaje natural con Ollama y revisar los fragmentos originales que utiliza para responder.

## Por qué lo construí

Durante DAM y en mis proyectos personales fui acumulando apuntes y documentación técnica en Markdown. A veces sabía que ya había escrito sobre algo, pero para encontrar la respuesta tenía que localizar el archivo y releerlo. Quería probar si podía hacer una pregunta con mis propias palabras y recibir una respuesta que me llevara al fragmento original, usando modelos que se ejecutaran en mi equipo.

## Qué hace hoy

Desde la interfaz de Streamlit puedes elegir una carpeta de apuntes, actualizar el índice y hacer una pregunta. La aplicación busca por significado, usa Ollama para responder a partir de los fragmentos recuperados y permite abrir cada fuente para ver el texto, el archivo, el encabezado y la línea de inicio aproximada. Si ningún fragmento supera el umbral de similitud, avisa de que no ha encontrado información suficiente y no llama al modelo de respuesta.

El índice se guarda en SQLite y se actualiza de forma incremental: con la misma configuración, no se vuelven a generar los embeddings de los archivos que no han cambiado. Ollama ejecuta en local tanto el modelo de embeddings como el de respuesta; la búsqueda ordena los fragmentos por similitud coseno.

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

Con Ollama ejecutándose en el mismo equipo, los documentos y el índice permanecen en local. Las fuentes permiten contrastar la respuesta del modelo, pero no garantizan que sea correcta.

El proyecto se ha desarrollado con asistencia de IA.

## Desarrollo guiado por especificaciones (SDD)

Antes de implementar el flujo definí en la [especificación](SPEC.md) qué archivos debía admitir, qué debía mostrar cada fuente y cuándo debía abstenerse la aplicación. El [registro de decisiones](DECISIONS.md) recoge por qué elegí Ollama y SQLite y cómo ajusté el umbral de recuperación. El [seguimiento del desarrollo](DEVELOPMENT.md) organiza la implementación por hitos y registra sus comprobaciones. Las pruebas con un proveedor simulado cubren, entre otros casos, la actualización incremental y la abstención; la evaluación con la colección ficticia mide la recuperación sin llamar al modelo de respuesta.

## Licencia

El código de este proyecto se distribuye bajo la licencia [MIT](LICENSE). Las dependencias y los modelos de Ollama tienen licencias propias.

## En el portafolio

En Contexto Cero me centré en **consultar** documentos que ya tenía. En [PaperTrail](https://github.com/txema9/PaperTrail) pasé a lo que ocurre antes de poder consultarlos: cómo llega un documento, cómo se procesa y cómo queda constancia del resultado. Los dos proyectos funcionan por separado.

## Documentos

- [Brief original](Contexto_Cero_Python_IA.md)
- [Especificación](SPEC.md)
- [Decisiones](DECISIONS.md)
- [Seguimiento del desarrollo](DEVELOPMENT.md)
- [Manual técnico](docs/TECHNICAL_MANUAL.md)
