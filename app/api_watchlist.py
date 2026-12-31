"""Endpoints de la lista de seguimiento. Nada cambia sin confirmación."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.limits import rate_limit
from app.repositories.watchlist_repository import (
    MemoryWatchlist,
    PostgresWatchlist,
    WatchlistRepository,
)
from app.services.answer_service import Llm, openai_llm
from app.services.intent_service import interpret
from app.services.recommend_service import normalize
from app.tools.catalog_tool import load_catalog

router = APIRouter(prefix="/watchlist", tags=["watchlist"])
_memory = MemoryWatchlist()


def get_repository() -> WatchlistRepository:
    return PostgresWatchlist(settings.database_url) if settings.database_url else _memory


class ProposalRequest(BaseModel):
    action: Literal["add", "remove"]
    title: str = Field(min_length=1, max_length=200)


class Proposal(BaseModel):
    proposal_id: str
    message: str


class MessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=300)


def get_llm() -> Llm | None:
    return openai_llm(settings) if settings.llm_api_key else None


class Watchlist(BaseModel):
    titles: list[str]


def _titles(repo: WatchlistRepository) -> Watchlist:
    names = {item["id"]: item["title_es"] for item in load_catalog()}
    return Watchlist(titles=[names.get(media_id, media_id) for media_id in repo.items()])


@router.get("", response_model=Watchlist)
def read_watchlist(repo: WatchlistRepository = Depends(get_repository)) -> Watchlist:
    return _titles(repo)


@router.post("/proposals", response_model=Proposal)
def propose(
    payload: ProposalRequest, repo: WatchlistRepository = Depends(get_repository)
) -> Proposal:
    wanted = normalize(payload.title)
    item = next(
        (i for i in load_catalog() if wanted == normalize(i["title_es"])), None
    )
    if item is None:
        raise HTTPException(status_code=404, detail="No conozco esa obra.")

    saved = item["id"] in repo.items()
    if saved == (payload.action == "add"):
        state = "ya está" if saved else "no está"
        raise HTTPException(status_code=409, detail=f"{item['title_es']} {state} en tu lista.")

    verb = "Añadir a" if payload.action == "add" else "Quitar de"
    return Proposal(
        proposal_id=repo.propose(payload.action, item["id"]),
        message=f"¿{verb} tu lista «{item['title_es']}»?",
    )


def _resolve(proposal_id: str, confirm: bool, repo: WatchlistRepository) -> Watchlist:
    if not repo.resolve(proposal_id, confirm):
        raise HTTPException(status_code=404, detail="La propuesta no existe o ha caducado.")
    return _titles(repo)


@router.post("/proposals/{proposal_id}/confirm", response_model=Watchlist)
def confirm(proposal_id: str, repo: WatchlistRepository = Depends(get_repository)) -> Watchlist:
    return _resolve(proposal_id, True, repo)


@router.post("/proposals/{proposal_id}/cancel", response_model=Watchlist)
def cancel(proposal_id: str, repo: WatchlistRepository = Depends(get_repository)) -> Watchlist:
    return _resolve(proposal_id, False, repo)


@router.post("/messages", response_model=Proposal, dependencies=[Depends(rate_limit)])
def message(
    payload: MessageRequest,
    repo: WatchlistRepository = Depends(get_repository),
    llm: Llm | None = Depends(get_llm),
) -> Proposal:
    """El modelo puede proponer, nunca confirmar."""
    action, title = interpret(payload.text, load_catalog(), llm)
    if action is None:
        raise HTTPException(
            status_code=422, detail="No he entendido si quieres añadir o quitar algo."
        )
    if title is None:
        raise HTTPException(status_code=404, detail="No reconozco ninguna obra en la orden.")
    return propose(ProposalRequest(action=action, title=title), repo)
