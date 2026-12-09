# Desarrollo

## Situación actual

La rama `main` contiene el MVP implementado por hitos. Un prototipo previo se conserva en la rama local `mvp-reference-local` como referencia; no se ha subido a la nueva historia de GitHub.

El equipo y Ollama se comprobaron el 2026-12-02: Windows, Python 3.12.10, Ollama 0.40.19, 32 GB de RAM y NVIDIA RTX 3070 con 8 GB de VRAM (según las capturas del propietario). Los modelos Qwen elegidos respondieron desde terminal y Ollama los ejecutó en GPU. La implementación actual de `main` está descrita en los hitos siguientes.

## Hitos

1. **Completado:** scaffold, brief y decisiones iniciales.
2. **Completado:** lector de Markdown con exclusiones y errores legibles. Se partió del prototipo local archivado y se volvió a verificar en esta rama: 3 pruebas aprobadas.
3. **Completado:** fragmentación con encabezados, tamaño límite y líneas de origen aproximadas. El bloque se adaptó desde el prototipo local y se verificó aquí: 7 pruebas aprobadas en total.
4. **Completado:** índice SQLite y recuperación por similitud coseno. Incluye reemplazo atómico, invalidación al cambiar configuración y ranking con umbral; 14 pruebas aprobadas en total. El diseño parte del prototipo local preservado y se verificó otra vez en `main`.
5. **Completado en el proveedor:** adaptador local Ollama para embeddings y chat, con errores normalizados y host limitado a loopback. 20 pruebas pasan; la prueba real devolvió embeddings de 1024 dimensiones y una respuesta en español citando `[S1]`. El proveedor parte del prototipo local preservado y volvió a verificarse en esta rama.
6. **Completado:** servicio con indexación incremental por SHA-256, búsqueda semántica, fuentes y abstención. 26 pruebas pasan. La prueba local con la demo indexó un documento en tres fragmentos; respondió una pregunta pertinente con fuentes y se abstuvo ante una pregunta fuera de la colección.
7. **Completado:** interfaz Streamlit para configurar colección/modelos, actualizar índice y consultar fuentes. El servidor escucha en loopback y la telemetría está desactivada. AppTest ejecuta la pantalla sin iniciar Ollama; 27 pruebas pasan en total.
8. **Completado:** manual técnico, evaluación de recuperación e instalación limpia. La demo indexó 3 documentos y 11 fragmentos; Recall@4 fue 7/7 (100 %) y la abstención fuera de tema 1/1 (100 %). Son solo ocho preguntas sobre datos ficticios, no una calibración general del umbral. La instalación editable en un venv temporal pasó las 27 pruebas y `pip check`; compilación del código también correcta.
9. **Completado:** revisión del manual técnico contra el brief, incluido el esquema SQLite, el manejo de errores y las pautas de mantenimiento.
10. **Completado:** botón para comprobar que Ollama responde y que ambos modelos configurados están instalados, antes de indexar. Usa la lista local de tags sin cargar ni descargar modelos; la suite quedó en 29 pruebas aprobadas.
11. **Completado:** mostrar la similitud coseno de cada fuente recuperada como señal comparativa y explicar su límite en la interfaz. 30 pruebas pasan.
12. **Completado:** ampliar la evaluación a 28 preguntas y comparar tres tamaños de fragmento y cinco umbrales. El valor provisional 0,45 dio 22/22 consultas relevantes y 6/6 abstenciones; en 0,55 se perdieron tres consultas. Los tamaños generaron 18, 18 y 15 fragmentos con métricas iguales, así que 900/120 sigue sin calibración general.
13. **Completado:** añadir la licencia MIT al código del proyecto y documentar que modelos y dependencias conservan licencias separadas.

Cada hito se añadirá y verificará antes de registrarlo en un commit. No se inventarán fechas ni se dividirá trabajo retrospectivamente.

## Convenciones

- Mantener módulos pequeños y comprensibles; no añadir frameworks RAG sin una necesidad medida.
- No escribir contenido de documentos en logs.
- Mantener modelos, rutas y endpoint configurables, sin secretos.
- Usar datos ficticios en la demo. Ignorar entorno virtual, modelos, cachés, secretos e índices locales en Git.
- Actualizar `DECISIONS.md` cuando cambien decisiones técnicas.
- Declarar la asistencia de IA y revisar el código antes de presentarlo.
