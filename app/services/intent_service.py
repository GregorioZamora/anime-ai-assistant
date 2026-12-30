"""Entiende órdenes como «apúntame Slam Dunk». Solo interpreta: no cambia nada."""

import logging
import re
import unicodedata
from typing import Any

from app.services.answer_service import Llm
from app.services.recommend_service import normalize

logger = logging.getLogger(__name__)

SYSTEM = (
    "Clasifica la orden sobre una lista de anime y manga. "
    'Devuelve JSON: {"action": "add"}, {"action": "remove"} o {"action": "none"}. '
    "Usa none si es una pregunta, una negación o no pide cambiar la lista."
)

ADD = re.compile(r"\b(anad|agreg|apunt|guard|pon|met|add)\w*")
REMOVE = re.compile(r"\b(quit|borr|elimin|sac|remov|delet)\w*")


def _plain(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def action_by_rules(text: str) -> str | None:
    plain = _plain(text)
    if re.match(r"\s*(no|don't)\b", plain):
        return None
    add, remove = bool(ADD.search(plain)), bool(REMOVE.search(plain))
    if add == remove:  # ninguna de las dos, o ambas: no se adivina
        return None
    return "add" if add else "remove"


def find_title(text: str, catalog: list[dict[str, Any]]) -> str | None:
    """La obra tiene que estar escrita en la orden: el modelo no puede elegirla."""
    message = normalize(_plain(text))
    found = [i["title_es"] for i in catalog if normalize(_plain(i["title_es"])) in message]
    return max(found, key=len, default=None)


def interpret(
    text: str, catalog: list[dict[str, Any]], llm: Llm | None = None
) -> tuple[str | None, str | None]:
    """Devuelve (acción, título). None en lo que no se haya entendido."""
    title = find_title(text, catalog)
    if llm is not None:
        try:
            action = llm(SYSTEM, text).get("action")
            return (action if action in ("add", "remove") else None), title
        except (TimeoutError, RuntimeError, ValueError, AttributeError):
            logger.exception("El LLM no está disponible; se usan reglas")
    return action_by_rules(text), title
