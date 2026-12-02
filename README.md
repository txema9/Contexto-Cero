# Contexto Cero

Proyecto Python para consultar una colección personal de apuntes Markdown con recuperación semántica y modelos locales. El alcance y las decisiones están en [la especificación](SPEC.md) y [el registro de decisiones](DECISIONS.md).

## Estado

El repositorio empieza con la estructura base y el primer módulo de ingesta Markdown. La aplicación aún no está completa. Se desarrolla por partes verificables, registrando cada hito real en Git.

## Entorno previsto

- Windows y Python 3.12.
- Ollama local; modelos ligeros de respuesta y embeddings seleccionados para la RTX 3070 de 8 GB.
- La interfaz y las dependencias se incorporarán conforme avance la implementación.

## Privacidad y asistencia

El diseño previsto mantiene documentos e índice en el equipo y llama solo a Ollama local. La respuesta del modelo requerirá revisión de sus fuentes.

Este proyecto se está preparando con asistencia de IA. La implementación se incorporará en hitos y el propietario revisará el código y practicará su explicación antes de presentarlo.

## Documentos

- [Brief original](Contexto_Cero_Python_IA.md)
- [Especificación](SPEC.md)
- [Decisiones](DECISIONS.md)
- [Seguimiento del desarrollo](DEVELOPMENT.md)
