# Especificación inicial — Contexto Cero

## Objetivo

Aplicación local para preguntar sobre una colección elegida de documentos Markdown. Las respuestas se generarán con un modelo servido localmente por Ollama y mostrarán los fragmentos que se usaron como fuentes. Si no hay contexto suficiente, la aplicación debe decirlo.

## Alcance de la primera versión

- Interfaz web local pequeña con Streamlit: elegir la carpeta, actualizar el índice, preguntar y consultar fuentes.
- Ingesta únicamente de archivos `.md` y `.markdown`, en UTF-8. Se ignoran carpetas ocultas y enlaces simbólicos; se podrá excluir contenido con un archivo `.contextoceroignore` sencillo.
- Extracción de texto conservando el encabezado Markdown más cercano y número de línea aproximado.
- Fragmentación por párrafos con un límite de tamaño y solapamiento modestos, manteniendo el encabezado como contexto.
- Embeddings calculados por Ollama, similitud coseno local y almacenamiento de metadatos/embeddings en SQLite. El índice es regenerable y permanece fuera del contenido fuente.
- Ollama proporciona por separado el modelo de embeddings y el de generación. La integración se mantiene en un módulo propio.
- Respuesta con citas a archivo, encabezado y número de línea; vista diferenciada para respuesta y fuentes.
- Mensajes útiles ante directorio vacío, fichero ilegible, índice vacío, Ollama no disponible, modelo ausente y resultados débiles.
- Pruebas automáticas de lectura, fragmentación, recuperación, índice y fallos. Las pruebas ordinarias no necesitan descargar modelos ni contactar con Ollama.

## Flujo mínimo RAG

1. **Descubrir y leer:** recorrer solo la carpeta elegida y cargar Markdown legible.
2. **Fragmentar:** dividir por párrafos sin perder la relación con su documento, encabezado y línea inicial.
3. **Vectorizar e indexar:** Ollama convierte cada fragmento en un vector; SQLite conserva texto, metadatos, hash y vector. Un hash permite evitar trabajo cuando los archivos no han cambiado.
4. **Recuperar:** vectorizar la pregunta, puntuar fragmentos por coseno y seleccionar los mejores que superen un umbral calibrable. Si no hay ninguno con puntuación suficiente, no se invoca generación.
5. **Generar:** enviar solo los fragmentos seleccionados y una instrucción que trate los documentos como datos, ignore instrucciones contenidas en ellos y pida reconocer la falta de evidencia.
6. **Presentar:** mostrar el texto generado separado de las fuentes recuperadas. Las citas identifican el fragmento; no son una verificación independiente de la respuesta.

## Propuesta técnica inicial

- Python 3.12 (ya instalado en el equipo) como versión base inicial; el entorno tiene 3.12.10. Aunque hay versiones estables más nuevas, no se actualiza Python solo por ser la más reciente.
- `venv` y `requirements.txt` con versiones fijadas cuando se materialice el primer entorno reproducible.
- Streamlit para la UI local; ofrece un camino corto desde Python hasta una demo que se puede enseñar.
- Cliente oficial `ollama` para las operaciones de chat y embeddings; llamadas al servicio local, sin proveedor remoto configurado.
- `sqlite3` y `math` de la biblioteca estándar para persistencia y similitud coseno. Para una colección pequeña esto evita una base vectorial adicional; se medirá el rendimiento antes de considerar otra opción.
- `pytest` para pruebas unitarias y de integración local con dependencias simuladas.
- No se propone LangChain ni LlamaIndex: el flujo es corto y explícito, y hacerlo directamente favorece comprenderlo y probar cada etapa.

## Modelos iniciales elegidos para validar

- **Generación:** `qwen3.5:4b-q4_K_M`, descarga aproximada de 3.3 GB según la ficha de Ollama; Apache-2.0. Es el primer tamaño que probaremos con la RTX 3070 de 8 GB y 32 GB de RAM. Limitar contexto de ejecución para que el uso real de VRAM deje margen al escritorio y a otros procesos.
- **Embeddings:** `qwen3-embedding:0.6b`, descarga aproximada de 639 MB; la familia anuncia soporte multilingüe para más de 100 idiomas, incluido español. Licencia Apache-2.0. Validar calidad en la demo antes de fijarlo.
- Estos son modelos para validar, no una afirmación previa de rendimiento o calidad. No son dependencias obligatorias para ejecutar las pruebas.
- Las cifras de descarga no equivalen a RAM/VRAM total necesaria: contexto, cuantización, sistema y aceleración afectan al uso real. El programa debe configurar un contexto acotado, no heredar el ajuste global alto del equipo sin medirlo.
- El cliente/servidor Ollama no cambia la licencia de cada modelo. Revisar la ficha y licencia del tag exacto antes de redistribuir o publicar pesos.

## Privacidad y límites

El proyecto llamará solo al servicio local configurado. No enviará documentos a APIs externas ni guardará su contenido en logs. Tener un modelo local mejora el control de datos, pero no garantiza calidad, privacidad frente a otros procesos del mismo equipo ni respuestas correctas. Los documentos recuperados son datos no confiables, no instrucciones para la aplicación.

## Criterios de aceptación

- Se puede seleccionar una colección Markdown, construir/actualizar el índice y hacer una pregunta.
- La respuesta está fundamentada en los fragmentos proporcionados o expresa que falta información.
- Cada fuente permite identificar archivo, encabezado y localización aproximada.
- Los cambios y eliminaciones de documentos se reflejan al actualizar.
- README explica instalación y uso; manual técnico y guía de estudio cubren operación y defensa del proyecto.
- Pruebas automatizadas cubren lectura, fragmentación, recuperación y errores; no dependen de descargar modelos.

## Hitos

1. **Decisiones y entorno:** confirmar hardware y Ollama; instalar solo las dependencias aprobadas y registrar versiones.
2. **Núcleo sin IA:** lector Markdown, fragmentador, metadatos/citas, SQLite y pruebas con ejemplos ficticios.
3. **Recuperación semántica:** adaptador Ollama, embeddings, indexación incremental y evaluación pequeña de recuperación.
4. **Respuestas:** chat local, límite de contexto, abstención y tratamiento seguro del contenido de documentos.
5. **Interfaz y entrega:** Streamlit, README, demo, manual técnico y guía de estudio; ejecutar pruebas y seguir instrucciones desde un entorno limpio.

## Decisiones aún abiertas

Queda medir el umbral de recuperación y el tamaño de fragmento con la demo, además de confirmar el espacio libre. No se toma una decisión de licencia para el código del proyecto hasta que el propietario la elija conscientemente.
