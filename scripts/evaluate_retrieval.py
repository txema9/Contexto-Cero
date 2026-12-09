"""Mide con Ollama local si la búsqueda recupera secciones esperadas."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

from contexto_cero.provider import OllamaProvider
from contexto_cero.service import ContextoCeroService

PROJECT_ROOT = Path(__file__).resolve().parents[1]
COLLECTION_PATH = PROJECT_ROOT / "examples" / "demo-notes"
QUESTIONS_PATH = PROJECT_ROOT / "evaluations" / "demo_questions.jsonl"
CHUNK_SIZES = (600, 900, 1200)
MINIMUM_SCORES = (0.15, 0.25, 0.35, 0.45, 0.55)


def _read_questions() -> list[dict[str, Any]]:
    with QUESTIONS_PATH.open(encoding="utf-8") as question_file:
        return [json.loads(line) for line in question_file if line.strip()]


def _leaf_heading(heading: str) -> str:
    return heading.rsplit(" > ", maxsplit=1)[-1]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    questions = _read_questions()
    relevant_cases = [case for case in questions if not case.get("expect_abstention", False)]
    abstention_cases = [case for case in questions if case.get("expect_abstention", False)]
    if not relevant_cases or not abstention_cases:
        raise ValueError("La evaluación necesita preguntas relevantes y casos de abstención.")

    print(
        f"Preguntas: {len(relevant_cases)} relevantes y {len(abstention_cases)} fuera de tema. "
        f"top-k=4; tamaños={CHUNK_SIZES}; umbrales={MINIMUM_SCORES}"
    )
    for chunk_size in CHUNK_SIZES:
        with tempfile.TemporaryDirectory(prefix="contexto-cero-eval-") as temporary_folder:
            database_path = Path(temporary_folder) / "evaluation.sqlite3"
            service = ContextoCeroService(
                COLLECTION_PATH,
                database_path,
                OllamaProvider(context_length=4096),
                chunk_size=chunk_size,
                minimum_score=-1.0,
            )
            summary = service.refresh_index()
            if summary.errors:
                raise RuntimeError(
                    f"La colección de demo contiene {len(summary.errors)} errores de lectura."
                )

            # La búsqueda se hace una vez por pregunta; después se simulan umbrales sobre los mismos scores.
            ranked_results = tuple(service.retrieve(case["question"]) for case in questions)
            print(f"\nChunk={chunk_size}: {summary.chunks_indexed} fragmentos")
            for minimum_score in MINIMUM_SCORES:
                relevant_hits = 0
                correct_abstentions = 0
                for case, results in zip(questions, ranked_results, strict=True):
                    accepted = tuple(result for result in results if result.score >= minimum_score)
                    if case.get("expect_abstention", False):
                        correct_abstentions += int(not accepted)
                    else:
                        expected = set(case.get("expected_headings", []))
                        relevant_hits += int(
                            any(_leaf_heading(result.chunk.heading) in expected for result in accepted)
                        )

                recall_at_k = relevant_hits / len(relevant_cases)
                abstention_accuracy = correct_abstentions / len(abstention_cases)
                print(
                    f"  umbral={minimum_score:.2f}: Recall@4 "
                    f"{relevant_hits}/{len(relevant_cases)} ({recall_at_k:.0%}); "
                    f"abstención {correct_abstentions}/{len(abstention_cases)} "
                    f"({abstention_accuracy:.0%})"
                )


if __name__ == "__main__":
    main()
