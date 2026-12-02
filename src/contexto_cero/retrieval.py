"""Búsqueda semántica sencilla sobre los vectores persistidos."""

from __future__ import annotations

import math
from dataclasses import dataclass

from contexto_cero.index import IndexedChunk, SQLiteVectorIndex


@dataclass(frozen=True)
class SearchResult:
    chunk: IndexedChunk
    score: float


def search_similar(
    index: SQLiteVectorIndex,
    query_vector: tuple[float, ...],
    *,
    limit: int = 4,
    minimum_score: float = 0.25,
) -> tuple[SearchResult, ...]:
    if limit < 1:
        raise ValueError("limit debe ser mayor que cero")
    if not math.isfinite(minimum_score) or not -1.0 <= minimum_score <= 1.0:
        raise ValueError("minimum_score debe ser finito y estar entre -1 y 1")

    results: list[SearchResult] = []
    for chunk in index.all_chunks():
        score = cosine_similarity(query_vector, chunk.vector)
        if score >= minimum_score:
            results.append(SearchResult(chunk, score))
    results.sort(key=lambda result: result.score, reverse=True)
    return tuple(results[:limit])


def cosine_similarity(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    if len(left) != len(right):
        raise ValueError("Los vectores deben tener la misma dimensión")
    if not left:
        return 0.0
    if not all(math.isfinite(value) for value in (*left, *right)):
        raise ValueError("Los vectores deben contener valores finitos")

    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return sum(a * b for a, b in zip(left, right, strict=True)) / (left_norm * right_norm)
