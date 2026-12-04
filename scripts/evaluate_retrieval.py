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


def _read_questions() -> list[dict[str, Any]]:
    with QUESTIONS_PATH.open(encoding="utf-8") as question_file:
        return [json.loads(line) for line in question_file if line.strip()]


def _leaf_heading(heading: str) -> str:
    return heading.rsplit(" > ", maxsplit=1)[-1]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    questions = _read_questions()
    with tempfile.TemporaryDirectory(prefix="contexto-cero-eval-") as temporary_folder:
        database_path = Path(temporary_folder) / "evaluation.sqlite3"
        service = ContextoCeroService(
            COLLECTION_PATH,
            database_path,
            OllamaProvider(context_length=4096),
        )
        summary = service.refresh_index()
        if summary.errors:
            raise RuntimeError(f"La colección de demo contiene {len(summary.errors)} errores de lectura.")

        relevant_cases = [case for case in questions if not case.get("expect_abstention", False)]
        relevant_hits = 0
        abstention_cases = [case for case in questions if case.get("expect_abstention", False)]
        correct_abstentions = 0

        print(
            f"Índice: {summary.documents_read} documentos, "
            f"{summary.chunks_indexed} fragmentos; top-k={service.top_k}, "
            f"umbral={service.minimum_score:.2f}"
        )
        for number, case in enumerate(questions, start=1):
            results = service.retrieve(case["question"])
            expected = set(case.get("expected_headings", []))
            is_abstention_case = case.get("expect_abstention", False)
            if is_abstention_case:
                passed = not results
                correct_abstentions += int(passed)
            else:
                passed = any(_leaf_heading(result.chunk.heading) in expected for result in results)
                relevant_hits += int(passed)

            first_result = (
                f"{_leaf_heading(results[0].chunk.heading)} ({results[0].score:.2f})"
                if results
                else "sin resultados"
            )
            status = "acierto" if passed else "fallo"
            print(f"{number}. {status}: {case['question']} -> {first_result}")

        recall_at_k = relevant_hits / len(relevant_cases) if relevant_cases else 0.0
        abstention_accuracy = (
            correct_abstentions / len(abstention_cases) if abstention_cases else 0.0
        )
        print(
            f"Recall@{service.top_k}: {relevant_hits}/{len(relevant_cases)} "
            f"({recall_at_k:.0%}); abstención: {correct_abstentions}/{len(abstention_cases)} "
            f"({abstention_accuracy:.0%})"
        )


if __name__ == "__main__":
    main()
