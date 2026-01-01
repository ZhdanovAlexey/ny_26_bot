from __future__ import annotations

import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import aiosqlite


Scenario = Literal["seva", "anya"]


def utcnow_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


def new_run_id() -> str:
    # Short-ish, URL-safe.
    return secrets.token_urlsafe(16)


@dataclass(frozen=True)
class RunRow:
    run_id: str
    user_id: int
    scenario: Scenario
    state: str
    payload: dict[str, Any]
    started_at: str
    finished_at: str | None
    cancelled_at: str | None


class Database:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        # Ensure parent directory exists for local development (e.g. ./data/app.db)
        try:
            Path(self.db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            # If db_path is something like ":memory:" or odd, just ignore.
            pass
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL;")
        await self._conn.execute("PRAGMA foreign_keys=ON;")
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("DB not connected")
        return self._conn

    async def init_schema(self) -> None:
        await self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
              user_id INTEGER PRIMARY KEY,
              username TEXT,
              first_name TEXT,
              last_name TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS runs (
              run_id TEXT PRIMARY KEY,
              user_id INTEGER NOT NULL,
              scenario TEXT NOT NULL,
              state TEXT NOT NULL,
              payload_json TEXT NOT NULL,
              started_at TEXT NOT NULL,
              finished_at TEXT,
              cancelled_at TEXT,
              FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_runs_user_id ON runs(user_id);
            CREATE INDEX IF NOT EXISTS idx_runs_active ON runs(user_id, scenario, finished_at, cancelled_at);

            CREATE TABLE IF NOT EXISTS events (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL,
              run_id TEXT,
              event_type TEXT NOT NULL,
              payload_json TEXT NOT NULL,
              created_at TEXT NOT NULL,
              FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
              FOREIGN KEY (run_id) REFERENCES runs(run_id) ON DELETE SET NULL
            );
            CREATE INDEX IF NOT EXISTS idx_events_user_id ON events(user_id);
            CREATE INDEX IF NOT EXISTS idx_events_run_id ON events(run_id);

            CREATE TABLE IF NOT EXISTS assets (
              key TEXT PRIMARY KEY,
              tg_file_id TEXT NOT NULL,
              tg_type TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );
            """
        )
        await self.conn.commit()

    async def upsert_user(self, user: Any) -> None:
        now = utcnow_iso()
        await self.conn.execute(
            """
            INSERT INTO users (user_id, username, first_name, last_name, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
              username=excluded.username,
              first_name=excluded.first_name,
              last_name=excluded.last_name,
              updated_at=excluded.updated_at
            """,
            (
                int(user.id),
                getattr(user, "username", None),
                getattr(user, "first_name", None),
                getattr(user, "last_name", None),
                now,
                now,
            ),
        )
        await self.conn.commit()

    async def log_event(
        self,
        *,
        user_id: int,
        run_id: str | None,
        event_type: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        await self.conn.execute(
            """
            INSERT INTO events (user_id, run_id, event_type, payload_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, run_id, event_type, json.dumps(payload or {}, ensure_ascii=False), utcnow_iso()),
        )
        await self.conn.commit()

    async def cancel_active_runs(self, *, user_id: int, scenario: Scenario) -> None:
        await self.conn.execute(
            """
            UPDATE runs
               SET cancelled_at=?
             WHERE user_id=?
               AND scenario=?
               AND finished_at IS NULL
               AND cancelled_at IS NULL
            """,
            (utcnow_iso(), user_id, scenario),
        )
        await self.conn.commit()

    async def create_run(self, *, user_id: int, scenario: Scenario, state: str, payload: dict[str, Any]) -> RunRow:
        run_id = new_run_id()
        started_at = utcnow_iso()
        await self.conn.execute(
            """
            INSERT INTO runs (run_id, user_id, scenario, state, payload_json, started_at, finished_at, cancelled_at)
            VALUES (?, ?, ?, ?, ?, ?, NULL, NULL)
            """,
            (run_id, user_id, scenario, state, json.dumps(payload, ensure_ascii=False), started_at),
        )
        await self.conn.commit()
        return RunRow(
            run_id=run_id,
            user_id=user_id,
            scenario=scenario,
            state=state,
            payload=payload,
            started_at=started_at,
            finished_at=None,
            cancelled_at=None,
        )

    async def get_active_run(self, *, user_id: int, scenario: Scenario) -> RunRow | None:
        cur = await self.conn.execute(
            """
            SELECT *
              FROM runs
             WHERE user_id=?
               AND scenario=?
               AND finished_at IS NULL
               AND cancelled_at IS NULL
             ORDER BY started_at DESC
             LIMIT 1
            """,
            (user_id, scenario),
        )
        row = await cur.fetchone()
        if row is None:
            return None
        payload = json.loads(row["payload_json"])
        return RunRow(
            run_id=row["run_id"],
            user_id=row["user_id"],
            scenario=row["scenario"],
            state=row["state"],
            payload=payload,
            started_at=row["started_at"],
            finished_at=row["finished_at"],
            cancelled_at=row["cancelled_at"],
        )

    async def update_run(self, *, run_id: str, state: str | None = None, payload: dict[str, Any] | None = None) -> None:
        parts: list[str] = []
        values: list[Any] = []
        if state is not None:
            parts.append("state=?")
            values.append(state)
        if payload is not None:
            parts.append("payload_json=?")
            values.append(json.dumps(payload, ensure_ascii=False))
        if not parts:
            return
        values.append(run_id)
        await self.conn.execute(f"UPDATE runs SET {', '.join(parts)} WHERE run_id=?", values)
        await self.conn.commit()

    async def finish_run(self, *, run_id: str) -> None:
        await self.conn.execute(
            "UPDATE runs SET finished_at=? WHERE run_id=? AND finished_at IS NULL",
            (utcnow_iso(), run_id),
        )
        await self.conn.commit()

    async def upsert_asset(self, *, key: str, tg_file_id: str, tg_type: str) -> None:
        await self.conn.execute(
            """
            INSERT INTO assets (key, tg_file_id, tg_type, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
              tg_file_id=excluded.tg_file_id,
              tg_type=excluded.tg_type,
              updated_at=excluded.updated_at
            """,
            (key, tg_file_id, tg_type, utcnow_iso()),
        )
        await self.conn.commit()

    async def get_asset(self, *, key: str) -> dict[str, str] | None:
        cur = await self.conn.execute("SELECT * FROM assets WHERE key=? LIMIT 1", (key,))
        row = await cur.fetchone()
        if row is None:
            return None
        return {"key": row["key"], "tg_file_id": row["tg_file_id"], "tg_type": row["tg_type"]}

    async def delete_asset(self, *, key: str) -> bool:
        cur = await self.conn.execute("DELETE FROM assets WHERE key=?", (key,))
        await self.conn.commit()
        return int(cur.rowcount or 0) > 0

    async def list_latest_progress(self) -> list[dict[str, Any]]:
        # Latest active run per user+scenario if exists, otherwise latest finished/cancelled.
        cur = await self.conn.execute(
            """
            WITH ranked AS (
              SELECT
                r.*,
                ROW_NUMBER() OVER (PARTITION BY r.user_id, r.scenario ORDER BY r.started_at DESC) AS rn
              FROM runs r
            )
            SELECT
              u.user_id, u.username, u.first_name, u.last_name,
              ranked.run_id, ranked.scenario, ranked.state,
              ranked.started_at, ranked.finished_at, ranked.cancelled_at
            FROM ranked
            JOIN users u ON u.user_id = ranked.user_id
            WHERE ranked.rn = 1
            ORDER BY ranked.started_at DESC
            LIMIT 50
            """
        )
        rows = await cur.fetchall()
        return [dict(r) for r in rows]


