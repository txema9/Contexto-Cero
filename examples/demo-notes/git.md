# Control de versiones

## Commits

Un commit debe representar un cambio completo y comprobado, como añadir el lector Markdown o integrar el índice SQLite. Un mensaje breve en modo imperativo ayuda a entender el propósito al recorrer el historial.

## Ramas

Una rama permite trabajar en un cambio sin alterar inmediatamente la línea principal. En un proyecto individual se puede usar una rama para una funcionalidad que requiera varios pasos y fusionarla cuando esté lista.

## Ignorar datos locales

`.gitignore` excluye artefactos que no forman parte del código, como el entorno virtual, cachés y el índice regenerable. Antes de publicar, conviene revisar `git status` para detectar documentos personales u otros datos accidentales.

## Remotos

`origin` es el nombre convencional del repositorio remoto. `git push` publica commits locales y `git pull` incorpora cambios remotos; antes de publicar, la rama local debe usar un formato de objetos compatible con el servidor.
