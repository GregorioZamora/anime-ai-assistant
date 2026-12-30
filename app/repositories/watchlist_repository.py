"""Guarda la lista y las propuestas, en PostgreSQL o en memoria."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Protocol

import psycopg

EXPIRES = timedelta(minutes=10)


class WatchlistRepository(Protocol):
    def items(self) -> list[str]: ...
    def propose(self, action: str, media_id: str) -> str: ...
    def resolve(self, proposal_id: str, confirm: bool) -> bool: ...


class MemoryWatchlist:
    """Para probar sin base de datos: se pierde al reiniciar."""

    def __init__(self) -> None:
        self._items: dict[str, None] = {}
        self._pending: dict[str, tuple[str, str, datetime]] = {}

    def items(self) -> list[str]:
        return list(self._items)

    def propose(self, action: str, media_id: str) -> str:
        proposal_id = str(uuid.uuid4())
        self._pending[proposal_id] = (action, media_id, datetime.now(timezone.utc))
        return proposal_id

    def resolve(self, proposal_id: str, confirm: bool) -> bool:
        # pop: una propuesta solo se puede usar una vez
        proposal = self._pending.pop(proposal_id, None)
        if proposal is None or datetime.now(timezone.utc) - proposal[2] > EXPIRES:
            return False
        action, media_id, _ = proposal
        if confirm and action == "add":
            self._items[media_id] = None
        elif confirm:
            self._items.pop(media_id, None)
        return True


class PostgresWatchlist:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)

    def _connect(self) -> psycopg.Connection:
        return psycopg.connect(self.database_url, connect_timeout=3)

    def items(self) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT media_id FROM watchlist ORDER BY added_at, media_id")
            return [row[0] for row in rows]

    def propose(self, action: str, media_id: str) -> str:
        proposal_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO watchlist_proposals (id, action, media_id) VALUES (%s, %s, %s)",
                (proposal_id, action, media_id),
            )
        return proposal_id

    def resolve(self, proposal_id: str, confirm: bool) -> bool:
        # Todo en una transacción. El UPDATE solo acierta si sigue pendiente,
        # así que dos confirmaciones a la vez no aplican el cambio dos veces
        with self._connect() as conn:
            row = conn.execute(
                """
                UPDATE watchlist_proposals SET status = %s
                WHERE id = %s AND status = 'pending' AND created_at > now() - %s
                RETURNING action, media_id
                """,
                ("confirmed" if confirm else "cancelled", proposal_id, EXPIRES),
            ).fetchone()
            if row is None:
                return False
            if confirm and row[0] == "add":
                conn.execute(
                    "INSERT INTO watchlist (media_id) VALUES (%s) ON CONFLICT DO NOTHING",
                    (row[1],),
                )
            elif confirm:
                conn.execute("DELETE FROM watchlist WHERE media_id = %s", (row[1],))
        return True
