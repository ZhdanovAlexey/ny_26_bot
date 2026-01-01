from __future__ import annotations

import os
from dataclasses import dataclass


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def _parse_admin_ids(raw: str) -> set[int]:
    raw = (raw or "").strip()
    if not raw:
        return set()
    ids: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        ids.add(int(part))
    return ids


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_user_ids: set[int]
    db_path: str
    log_level: str = "INFO"


def load_config() -> Config:
    # Optional: load .env locally (docker-compose uses env_file).
    # If .env is missing, that's fine.
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv()
    except Exception:
        pass

    return Config(
        bot_token=_require_env("BOT_TOKEN"),
        admin_user_ids=_parse_admin_ids(os.getenv("ADMIN_USER_IDS", "")),
        # Local-friendly default; in Docker we override to /data/app.db
        db_path=os.getenv("DB_PATH", "./data/app.db"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )


