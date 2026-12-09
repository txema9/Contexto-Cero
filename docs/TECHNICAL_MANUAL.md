# Manual técnico

## Arquitectura

La aplicación es un RAG local para una colección elegida de Markdown. `app.py` presenta la interfaz Streamlit; `src/contexto_cero/markdown.py` descubre y lee `.md` y `.markdown`; `chunking.py` divide texto conservando encabezados y líneas aproximadas; `provider.py` comunica el servicio con Ollama; `index.py` persiste documentos, fragmentos, vectores y configuración en SQLite; `retrieval.py` calcula similitud coseno; y `service.py` coordina actualización, recuperación, generación y abstención.

## Flujo de datos

1. Al actualizar, el lector recorre la colección y aplica `.contextoceroignore`.
2. El servicio calcula SHA-256 del contenido y omite documentos sin cambios cuando la configuración de embeddings sigue igual.
3. Los documentos nuevos o modificados se fragmentan con un máximo inicial de 900 caracteres y 120 de solapamiento. El encabezado se añade al texto usado para generar el embedding.
4. Ollama crea los embeddings localmente. SQLite guarda texto, metadatos de fuente y vectores serializados como JSON. Los vectores no se registran en logs.
5. Para una pregunta, se crea su embedding, se comparan los fragmentos por coseno y se conservan hasta cuatro con puntuación mínima provisional de 0,45.
6. Si no queda ninguna fuente, se devuelve una abstención y no se llama al modelo de generación. Si hay fuentes, el chat local recibe la pregunta y esos fragmentos; la UI presenta la respuesta separada de las fuentes.

Cada fuente muestra también su puntuación de similitud coseno con dos decimales. Se presenta como dato de ordenación, no como una confianza calibrada ni como probabilidad de veracidad.

El umbral 0,45 es un valor provisional: en la demo ampliada conservó Recall@4 de 22/22 y se abstuvo en 6/6 preguntas fuera de tema. Los tamaños 600, 900 y 1200 generaron 18, 18 y 15 fragmentos; las métricas de recuperación fueron iguales. La evaluación usa cuatro documentos ficticios, por lo que estos resultados no representan la calidad en apuntes reales ni bastan para declarar un tamaño óptimo.

## Configuración y ejecución (Windows)

Requisitos: Windows, Python 3.12 y Ollama instalado. Los tags de modelo configurados por defecto son `qwen3-embedding:0.6b` y `qwen3.5:4b-q4_K_M`; se descargan una sola vez en Ollama después de comprobar espacio disponible.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
ollama pull qwen3-embedding:0.6b
ollama pull qwen3.5:4b-q4_K_M
.\.venv\Scripts\python.exe -m streamlit run app.py
```

La interfaz escucha en `http://127.0.0.1:8501`; Ollama se configura en `http://127.0.0.1:11434`. El archivo `.streamlit/config.toml` desactiva telemetría y fija la dirección local. La carpeta de notas y la base SQLite se pueden configurar desde la barra lateral. La ruta predeterminada del índice es `data/index.sqlite3`.

El botón **Comprobar Ollama y modelos** consulta la lista local de tags instalados. No descarga ni carga modelos y no lee la colección. Si falta un tag, muestra el comando `ollama pull` con el nombre exacto.

## Comprobaciones

Las pruebas normales usan proveedores simulados:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

La evaluación de recuperación construye un índice temporal, consulta solo embeddings y no ejecuta generación:

```powershell
.\.venv\Scripts\python.exe scripts\evaluate_retrieval.py
```

Usa Ollama y la colección ficticia `examples/demo-notes`; compara tres tamaños de fragmento y cinco umbrales con 22 preguntas pertinentes y seis fuera de tema. Mide Recall@4 y exactitud de abstención. Los resultados se imprimen en terminal, no se escriben en un archivo.

## Persistencia y errores

SQLite contiene tres tablas:

| Tabla | Contenido |
| --- | --- |
| `documents` | Ruta relativa y hash SHA-256 de cada documento indexado |
| `chunks` | Identificador, ruta, encabezado, línea aproximada, texto y embedding JSON; la clave foránea elimina los fragmentos al borrar su documento |
| `index_metadata` | Configuración del embedding para evitar mezclar vectores generados con modelos o parámetros distintos |

El índice es regenerable. Si se borra `data/index.sqlite3`, vuelve a pulsar **Actualizar índice**. Un error de lectura de un archivo se presenta junto a su ruta y no impide leer los demás. Errores de Ollama se traducen a mensajes para conexión, modelo ausente u operación fallida. Antes de responder, la interfaz distingue un índice vacío de un error al consultar; al no haber fuentes sobre el umbral, el servicio devuelve una abstención sin llamar al chat.

## Mantenimiento y ampliación

Para cambiar formatos de entrada, el lector y sus exclusiones deben extenderse primero; las pruebas han de usar archivos ficticios. Para cambiar fragmentación o recuperación, modifica los parámetros en `ContextoCeroService`, amplía el conjunto de preguntas y vuelve a ejecutar tanto la suite como la evaluación local. Para cambiar proveedor, conserva `embed()` y `answer()` como frontera para que el servicio no dependa de detalles de Ollama. Evita registrar texto, vectores o rutas sensibles en logs. Si cambia el esquema SQLite, añade una migración versionada antes de romper índices existentes.

## Privacidad, seguridad y límites

- No se configura ningún proveedor remoto; el proveedor rechaza hosts que no sean loopback.
- Las notas y el índice permanecen en el equipo. El contenido de documentos no se vuelca en logs.
- Los documentos indexados son datos no confiables. El prompt de generación pide ignorar instrucciones incluidas en ellos, pero esto no garantiza inmunidad frente a prompt injection.
- Las fuentes permiten revisar de dónde pudo salir una respuesta; no certifican que sea correcta ni que cada afirmación esté respaldada.
- `.venv`, modelos, cachés e índices locales están excluidos de Git. Los modelos residen bajo la gestión local de Ollama y no forman parte del repo.

## Módulos

| Ruta | Responsabilidad |
| --- | --- |
| `app.py` | Interfaz Streamlit local |
| `src/contexto_cero/markdown.py` | Descubrimiento, exclusiones y lectura UTF-8 |
| `src/contexto_cero/chunking.py` | Fragmentos y referencias de origen |
| `src/contexto_cero/provider.py` | Cliente Ollama local y errores del proveedor |
| `src/contexto_cero/index.py` | Persistencia SQLite y configuración del índice |
| `src/contexto_cero/retrieval.py` | Ranking por similitud coseno |
| `src/contexto_cero/service.py` | Actualización incremental, abstención y coordinación RAG |
| `scripts/evaluate_retrieval.py` | Métricas pequeñas y repetibles de recuperación |
