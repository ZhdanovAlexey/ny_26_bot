from __future__ import annotations

import asyncio
import random

from aiogram import Bot
from aiogram.enums import ChatAction


async def typing(bot: Bot, chat_id: int, seconds: float) -> None:
    # Telegram shows typing for ~5 seconds; we refresh a bit for longer delays.
    remaining = max(0.0, float(seconds))
    while remaining > 0:
        await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
        step = min(4.5, remaining)
        await asyncio.sleep(step)
        remaining -= step


def rand_delay(a: float, b: float) -> float:
    return random.uniform(a, b)


def chance(p: float) -> bool:
    return random.random() < p


