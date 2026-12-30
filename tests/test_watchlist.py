import psycopg
import pytest
from fastapi.testclient import TestClient

from app.api_watchlist import get_repository
from app.main import app
from app.repositories.watchlist_repository import MemoryWatchlist, PostgresWatchlist

URL = "postgresql://postgres:postgres@localhost:5432/anime_ai"


@pytest.fixture
def client():
    repo = MemoryWatchlist()
    app.dependency_overrides[get_repository] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()


def propose(client, action="add", title="slam dunk"):
    return client.post("/watchlist/proposals", json={"action": action, "title": title})


def test_nothing_changes_until_confirmed(client) -> None:
    proposal = propose(client).json()
    assert client.get("/watchlist").json() == {"titles": []}

    url = f"/watchlist/proposals/{proposal['proposal_id']}/confirm"
    assert client.post(url).json() == {"titles": ["Slam Dunk"]}
    assert client.post(url).status_code == 404  # solo se usa una vez


def test_cancelled_proposal_does_nothing(client) -> None:
    proposal_id = propose(client).json()["proposal_id"]
    client.post(f"/watchlist/proposals/{proposal_id}/cancel")
    assert client.post(f"/watchlist/proposals/{proposal_id}/confirm").status_code == 404
    assert client.get("/watchlist").json() == {"titles": []}


def test_rejects_impossible_proposals(client) -> None:
    assert propose(client, title="Naruto").status_code == 404
    assert propose(client, action="remove").status_code == 409


def test_postgres_repository() -> None:
    """Necesita la base de datos con la migración 005."""
    try:
        with psycopg.connect(URL, connect_timeout=2) as conn:
            conn.execute("SELECT 1 FROM watchlist_proposals LIMIT 1")
    except (psycopg.OperationalError, psycopg.errors.UndefinedTable):
        pytest.skip("Base de datos no disponible")

    repo = PostgresWatchlist(URL)
    media_id = "prueba-test"
    try:
        add = repo.propose("add", media_id)
        assert media_id not in repo.items()
        assert repo.resolve(add, True) and media_id in repo.items()
        assert not repo.resolve(add, True)
        assert repo.resolve(repo.propose("remove", media_id), True)
        assert media_id not in repo.items()
    finally:
        with psycopg.connect(URL) as conn:
            conn.execute("DELETE FROM watchlist WHERE media_id = %s", (media_id,))
            conn.execute("DELETE FROM watchlist_proposals WHERE media_id = %s", (media_id,))
