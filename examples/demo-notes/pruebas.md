# Pruebas de software

## Pruebas unitarias

Una prueba unitaria comprueba una unidad pequeña con dependencias controladas. Por ejemplo, se puede verificar la similitud coseno con dos vectores conocidos sin iniciar Ollama ni abrir una base externa.

## Pruebas de integración

Una prueba de integración comprueba que varios módulos colaboran como se espera. En Contexto Cero se usa SQLite temporal para verificar que un documento reemplazado conserva sus fragmentos y que los cambios en la colección se reflejan al actualizar.

## Dobles de prueba

Un proveedor simulado devuelve embeddings fijos y respuestas conocidas. Esto hace que las pruebas sean rápidas y repetibles, aunque no dice nada sobre la calidad semántica del modelo real.

## Evaluación de recuperación

La evaluación usa preguntas con secciones esperadas. Se mide si aparece al menos una sección relevante entre los cuatro resultados. Un conjunto pequeño sirve como comprobación inicial, no como prueba de calidad general.
