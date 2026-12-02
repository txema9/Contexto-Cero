"""Persistencia local de documentos, fragmentos y vectores."""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from contexto_cero.chunking import SourceChunk


@dataclass(frozen=True)
class EmbeddedChunk:
    source: SourceChunk
    vector: tuple[float, ...]


@dataclass(frozen=True)
class IndexedChunk:
    chunk_id: str
    relative_path: str
    heading: str
    start_line: int
    text: str
    vector: tuple[float, ...]


class SQLiteVectorIndex:
    """Índice pequeño y regenerable, sin extensión vectorial externa."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_schema()

    def document_hash(self, relative_path: str) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT content_hash FROM documents WHERE relative_path = ?",
                (relative_path,),
            ).fetchone()
        return None if row is None else str(row[0])

    def embedding_configuration(self) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT value FROM index_metadata WHERE key = 'embedding_configuration'"
            ).fetchone()
        return None if row is None else str(row[0])

    def prepare_for_embedding_configuration(self, configuration: str) -> bool:
        """Vacía el índice si el modelo o los parámetros de embeddings cambiaron."""

        with self._connect() as connection:
            with connection:
                row = connection.execute(
                    "SELECT value FROM index_metadata WHERE key = 'embedding_configuration'"
                ).fetchone()
                previous = None if row is None else str(row[0])
                if previous == configuration:
                    return False
                connection.execute("DELETE FROM documents")
                connection.execute(
                    """INSERT INTO index_metadata (key, value)
                       VALUES ('embedding_configuration', ?)
                       ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
                    (configuration,),
                )
                return True

    def replace_document(
        self,
        relative_path: str,
        content_hash: str,
        chunks: Iterable[EmbeddedChunk],
    ) -> None:
        """Reemplaza metadatos y fragmentos en una transacción."""

        rows = []
        for chunk in chunks:
            if chunk.source.relative_path != relative_path:
                raise ValueError("La ruta del fragmento no coincide con la del documento")
            vector = tuple(float(value) for value in chunk.vector)
            if not vector or not all(math.isfinite(value) for value in vector):
                raise ValueError("Cada embedding debe contener valores numéricos finitos")
            rows.append(
                (
                    _chunk_id(chunk.source),
                    relative_path,
                    chunk.source.heading,
                    chunk.source.start_line,
                    chunk.source.text,
                    json.dumps(vector, separators=(",", ":"), allow_nan=False),
                )
            )

        with self._connect() as connection:
            with connection:
                connection.execute(
                    """INSERT INTO documents (relative_path, content_hash)
                       VALUES (?, ?)
                       ON CONFLICT(relative_path) DO UPDATE SET content_hash = excluded.content_hash""",
                    (relative_path, content_hash),
                )
                connection.execute("DELETE FROM chunks WHERE relative_path = ?", (relative_path,))
                connection.executemany(
                    """INSERT INTO chunks
                       (chunk_id, relative_path, heading, start_line, text, embedding_json)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    rows,
                )

    def remove_missing_documents(self, current_paths: Iterable[str]) -> int:
        """Elimina documentos ya ausentes en la colección actual."""

        paths = tuple(sorted(set(current_paths)))
        with self._connect() as connection:
            with connection:
                if not paths:
                    cursor = connection.execute("DELETE FROM documents")
                else:
                    placeholders = ",".join("?" for _ in paths)
                    cursor = connection.execute(
                        f"DELETE FROM documents WHERE relative_path NOT IN ({placeholders})",
                        paths,
                    )
                return cursor.rowcount

    def all_chunks(self) -> tuple[IndexedChunk, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT chunk_id, relative_path, heading, start_line, text, embedding_json
                   FROM chunks ORDER BY relative_path, start_line, chunk_id"""
            ).fetchall()
        return tuple(
            IndexedChunk(
                chunk_id=row[0],
                relative_path=row[1],
                heading=row[2],
                start_line=row[3],
                text=row[4],
                vector=tuple(json.loads(row[5])),
            )
            for row in rows
        )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _create_schema(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """CREATE TABLE IF NOT EXISTS documents (
                       relative_path TEXT PRIMARY KEY,
                       content_hash TEXT NOT NULL
                   );
                   CREATE TABLE IF NOT EXISTS chunks (
                       chunk_id TEXT PRIMARY KEY,
                       relative_path TEXT NOT NULL,
                       heading TEXT NOT NULL,
                       start_line INTEGER NOT NULL,
                       text TEXT NOT NULL,
                       embedding_json TEXT NOT NULL,
                       FOREIGN KEY (relative_path) REFERENCES documents(relative_path) ON DELETE CASCADE
                   );
                   CREATE INDEX IF NOT EXISTS chunks_by_path ON chunks(relative_path);
                   CREATE TABLE IF NOT EXISTS index_metadata (
                       key TEXT PRIMARY KEY,
                       value TEXT NOT NULL
                   );
                   PRAGMA user_version = 1;"""
            )


def _chunk_id(chunk: SourceChunk) -> str:
    identity = "\0".join(
        (chunk.relative_path, chunk.heading, str(chunk.start_line), chunk.text)
    )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()
