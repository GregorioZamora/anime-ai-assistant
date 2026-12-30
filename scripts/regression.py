"""Comprueba las respuestas completas de /ask. Con LLM tarda varios minutos.

Uso:  python -m scripts.regression
"""

import json
import sys
from collections.abc import Callable
from pathlib import Path
from time import perf_counter
from typing import Any

from app.config import settings
from app.schemas import AskResponse
from app.services.answer_service import ABSTAIN, ABSTAIN_EN, ask, is_english
from app.tools.catalog_tool import load_catalog

CASES = Path(__file__).resolve().parents[1] / "eval" / "regression.json"


def check(case: dict[str, Any], response: AskResponse, media: dict[str, str]) -> list[str]:
    """Devuelve los problemas de una respuesta; lista vacía si está bien."""
    abstained = response.reply in (ABSTAIN, ABSTAIN_EN)
    if case["abstain"]:
        return [] if abstained else ["debía abstenerse"]
    if abstained:
        return ["se abstuvo y había respuesta"]

    problems = []
    cited = set(response.citations)
    if case["expected"] and not cited & set(case["expected"]):
        problems.append(f"cita otra cosa: {sorted(cited)}")
    wanted = case["media_type"]
    if wanted and any(media.get(c.split(":")[0]) not in (wanted, "both") for c in cited):
        problems.append(f"cita algo que no es {wanted}")
    # Sin LLM se devuelven los textos tal cual, en español
    if response.mode == "llm" and is_english(response.reply) != (case["language"] == "en"):
        problems.append("contesta en otro idioma")
    return problems


def run(
    cases: list[dict[str, Any]], answer: Callable[[str], AskResponse]
) -> tuple[list[tuple[str, list[str]]], list[float]]:
    media = {item["id"]: item["media_type"] for item in load_catalog()}
    failures, seconds = [], []
    for case in cases:
        start = perf_counter()
        try:
            problems = check(case, answer(case["question"]), media)
        except (TimeoutError, RuntimeError, ValueError) as exc:
            problems = [f"error: {exc}"]
        seconds.append(perf_counter() - start)
        if problems:
            failures.append((case["question"], problems))
    return failures, seconds


def main() -> None:
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    failures, seconds = run(cases, lambda question: ask(question, settings))
    for question, problems in failures:
        print(f"FALLA: {question} -> {'; '.join(problems)}")
    ordered = sorted(seconds)
    print(f"Correctas: {len(cases) - len(failures)}/{len(cases)}")
    print(f"Tiempo: mediana {ordered[len(ordered) // 2]:.1f} s, máximo {ordered[-1]:.1f} s")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
