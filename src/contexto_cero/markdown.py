"""Carga segura y predecible de una colección local de Markdown."""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class MarkdownDocument:
    """Documento leído y asociado a su ruta dentro de la colección."""

    path: Path
    relative_path: str
    content: str


@dataclass(frozen=True)
class IngestionError:
    """Error de lectura que no impide cargar el resto de la colección."""

    relative_path: str
    message: str


@dataclass(frozen=True)
class IngestionResult:
    documents: tuple[MarkdownDocument, ...]
    errors: tuple[IngestionError, ...]


class CollectionError(ValueError):
    """La carpeta seleccionada no puede usarse como colección."""


def load_markdown_collection(folder: str | Path) -> IngestionResult:
    """Lee Markdown UTF-8 y omite rutas ocultas, enlaces y exclusiones."""

    root = Path(folder).expanduser()
    try:
        root = root.resolve(strict=True)
    except OSError as error:
        raise CollectionError(f"No se puede abrir la carpeta: {folder}") from error

    if not root.is_dir():
        raise CollectionError(f"La ruta no es una carpeta: {folder}")

    patterns = _read_ignore_patterns(root)
    documents: list[MarkdownDocument] = []
    errors: list[IngestionError] = []

    for current, directory_names, file_names in os.walk(root, followlinks=False):
        current_path = Path(current)
        directory_names[:] = sorted(
            name
            for name in directory_names
            if not name.startswith(".")
            and not (current_path / name).is_symlink()
            and not _is_excluded((current_path / name).relative_to(root).as_posix(), patterns)
        )

        for name in sorted(file_names):
            path = current_path / name
            if name.startswith(".") or path.is_symlink():
                continue
            if path.suffix.casefold() not in {".md", ".markdown"}:
                continue

            relative_path = path.relative_to(root).as_posix()
            if _is_excluded(relative_path, patterns):
                continue

            try:
                # utf-8-sig también admite UTF-8 plano y elimina el BOM si el editor lo añadió.
                content = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError) as error:
                errors.append(IngestionError(relative_path, _read_error_message(error)))
                continue

            documents.append(MarkdownDocument(path, relative_path, content))

    return IngestionResult(tuple(documents), tuple(errors))


def _read_ignore_patterns(root: Path) -> tuple[str, ...]:
    ignore_file = root / ".contextoceroignore"
    if not ignore_file.exists():
        return ()

    try:
        lines = ignore_file.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as error:
        raise CollectionError(
            f"No se puede leer .contextoceroignore: {_read_error_message(error)}"
        ) from error

    return tuple(
        line.strip().replace("\\", "/")
        for line in lines
        if line.strip() and not line.lstrip().startswith("#")
    )


def _is_excluded(relative_path: str, patterns: tuple[str, ...]) -> bool:
    normalized = relative_path.strip("/")
    for pattern in patterns:
        clean_pattern = pattern.strip("/")
        if fnmatch.fnmatchcase(normalized, clean_pattern):
            return True
        if pattern.endswith("/") and normalized.startswith(clean_pattern + "/"):
            return True
    return False


def _read_error_message(error: OSError | UnicodeError) -> str:
    if isinstance(error, UnicodeError):
        return "El archivo no contiene texto UTF-8 válido."
    if isinstance(error, PermissionError):
        return "No hay permiso para leer este archivo."
    return "No se pudo leer este archivo."
