# Registro de decisiones

## D-001 — Alcance inicial

- **Estado:** aceptada.
- **Decisión:** construir una aplicación local para preguntar sobre notas Markdown, mostrar fuentes y abstenerse si no hay evidencia suficiente.
- **Motivo:** alcance acotado y útil para aprender recuperación aumentada por generación.

## D-002 — Python 3.12

- **Estado:** aceptada para el equipo actual.
- **Decisión:** usar Python 3.12, ya instalado en el equipo.
- **Motivo:** base disponible y compatible con el proyecto.

## D-003 — Modelos locales

- **Estado:** elegidos para validar.
- **Decisión:** Ollama con `qwen3.5:4b-q4_K_M` para responder y `qwen3-embedding:0.6b` para embeddings.
- **Motivo:** tamaños iniciales apropiados para probar en la RTX 3070 de 8 GB; ambos respondieron a peticiones locales y se ejecutaron en GPU.
- **Pendiente:** medir calidad y uso sostenido dentro de la aplicación.

## D-004 — Historial Git por hitos

- **Estado:** aceptada.
- **Decisión:** registrar bloques funcionales cuando se implementen y verifiquen. No inventar fechas ni dividir retrospectivamente un resultado.
- **Contexto:** la implementación inicial se preservó en la rama local `mvp-reference-local`; la nueva rama `main` comienza desde el scaffold.

## D-005 — Licencia del código

- **Estado:** aceptada.
- **Decisión:** publicar el código del proyecto bajo la licencia MIT.
- **Motivo:** es un portfolio público cuyo propietario permite reutilizar, modificar y distribuir el código si se conservan el aviso de copyright y la licencia. Se usa el identificador público `txema9` en el aviso para no publicar el nombre legal.
- **Límite:** las licencias de dependencias y modelos son independientes; esta licencia no las reemplaza.

## D-006 — Lectura de Markdown

- **Estado:** elegida para el primer módulo.
- **Decisión:** admitir `.md` y `.markdown` en UTF-8, omitir nombres/rutas ocultas y enlaces simbólicos, y aceptar exclusiones sencillas en `.contextoceroignore`.
- **Motivo:** limitar la ingesta a archivos de texto que se puedan inspeccionar y recorrer de forma predecible.

## D-007 — Fragmentación

- **Estado:** aceptada como base inicial.
- **Decisión:** limitar los fragmentos a 900 caracteres con 120 de solapamiento, preferir finales de párrafo o palabra, y conservar encabezado y línea inicial aproximada.
- **Motivo:** los pasajes recuperados siguen siendo manejables y pueden volver al documento de origen; las cifras se revisarán con una evaluación de recuperación.

## D-008 — Persistencia y recuperación

- **Estado:** aceptada para colecciones personales pequeñas.
- **Decisión:** guardar documentos, chunks, vectores JSON y configuración en SQLite; calcular la similitud coseno en Python.
- **Motivo:** no requiere una base vectorial adicional y permite reemplazar un documento en una transacción.
- **Parámetros actuales:** devolver hasta cuatro resultados con puntuación coseno mínima de 0.45. Se eligió provisionalmente tras comparar cinco umbrales en la demo; aún debe medirse con colecciones reales antes de considerarlo definitivo.
- **Fragmentación:** se mantiene el valor de 900 caracteres y 120 de solapamiento. La matriz probó 600, 900 y 1200 caracteres: 600 y 900 produjeron 18 fragmentos, 1200 produjo 15, con las mismas métricas en el conjunto ficticio. No hay evidencia suficiente para cambiar el tamaño actual.

## D-009 — Cliente de Ollama

- **Estado:** aceptada.
- **Decisión:** usar el cliente oficial `ollama==0.6.4` con el servicio local en `127.0.0.1:11434`; rechazar hosts que no sean loopback.
- **Operaciones:** embeddings por lotes y chat no transmitido en streaming; contexto de chat inicial de 4096 tokens.
- **Motivo:** separar la API de modelos del resto de la lógica y mantener los documentos en el equipo.

## D-010 — Coordinación RAG

- **Estado:** aceptada.
- **Decisión:** calcular SHA-256 por documento para evitar embeddings repetidos; precomputar embeddings antes de invalidar el índice si cambia la configuración; preservar documentos que no se puedan leer.
- **Recuperación:** si ningún resultado supera el umbral inicial, no llamar al modelo de chat y devolver una abstención.
- **Motivo:** reducir trabajo repetido y evitar generar respuestas sin evidencia recuperada.

## D-011 — Interfaz local

- **Estado:** aceptada.
- **Decisión:** usar `streamlit==1.68.0`, enlazar el servidor a `127.0.0.1` y desactivar telemetría de uso.
- **Motivo:** ofrecer una demo sencilla sin crear un proveedor remoto ni exponer la colección en la red local.

## D-012 — Evaluación de recuperación

- **Estado:** aceptada como comprobación inicial.
- **Decisión:** conservar 28 preguntas ficticias en JSONL: 22 con sección esperada y seis fuera de tema. El script crea índices SQLite temporales y compara tres tamaños de fragmento y cinco umbrales; mide Recall@4 y exactitud de abstención sin invocar el modelo de chat.
- **Resultado observado:** umbral 0.45 dio Recall@4 de 22/22 y abstención de 6/6; 0.25 dio 22/22 y 2/6; 0.55 dio 19/22 y 6/6.
- **Límite:** el corpus contiene cuatro notas ficticias. Los resultados ayudan a elegir un valor provisional, pero no demuestran calidad en apuntes personales ni calibran estadísticamente el umbral.

## D-013 — Comprobación de Ollama

- **Estado:** aceptada.
- **Decisión:** ofrecer una acción explícita en la interfaz para consultar los modelos instalados en Ollama y compararlos con los tags configurados.
- **Motivo:** descubrir errores de instalación antes de indexar. La comprobación no inicia inferencia, no descarga modelos y solo contacta con el Ollama local.

## D-014 — Mostrar similitud de fuentes

- **Estado:** aceptada.
- **Decisión:** mostrar junto a cada fuente su puntuación coseno con dos decimales y explicar en la UI que solo sirve para ordenar resultados.
- **Motivo:** hacer visible por qué un fragmento aparece antes que otro sin presentar la puntuación como una probabilidad de acierto.
