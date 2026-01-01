from __future__ import annotations

import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.config import load_config  # noqa: E402
from bot.db import Database  # noqa: E402


async def main() -> None:
    cfg = load_config()
    db = Database(cfg.db_path)
    await db.connect()
    await db.init_schema()
    await db.close()
    print(f"OK: schema created at {cfg.db_path}")


if __name__ == "__main__":
    asyncio.run(main())


