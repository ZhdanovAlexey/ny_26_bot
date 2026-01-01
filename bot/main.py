from __future__ import annotations

import asyncio
import logging
import random
from typing import Any

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import Command, CommandObject
from aiogram.exceptions import TelegramNetworkError
from aiogram.types import CallbackQuery, Message

from bot.config import load_config
from bot.content import COUPONS_BY_ID
from bot.db import Database
from bot.keyboards import kb_options, kb_single_button
from bot.scenarios import format_summary, init_run_payload, register_award
from bot.utils import chance, rand_delay, typing


router = Router()
logger = logging.getLogger("ny26")


def is_admin(cfg: Any, user_id: int) -> bool:
    return user_id in (cfg.admin_user_ids or set())

def _user_label(user: Any) -> str:
    if not user:
        return "<unknown>"
    uid = getattr(user, "id", None)
    first = (getattr(user, "first_name", None) or "").strip()
    username = (getattr(user, "username", None) or "").strip()
    if first and username:
        return f"{first} (@{username}, {uid})"
    if first:
        return f"{first} ({uid})"
    if username:
        return f"@{username} ({uid})"
    return str(uid)


def log_human(*, user: Any, scenario: str | None, run_id: str | None, state: str | None, msg: str) -> None:
    logger.info(
        "%s | scenario=%s run=%s state=%s | %s",
        _user_label(user),
        scenario or "-",
        (run_id or "-")[:10],
        state or "-",
        msg,
    )

async def _send_admin_menu(message: Message) -> None:
    await message.answer(
        "🔧 Админ-режим.\n\n"
        "Команды:\n"
        "- /stats — кто где находится\n"
        "- /reset <user_id> — сбросить активный прогон\n"
        "- /asset_save <key> (ответом на фото/гиф) — сохранить file_id\n"
        "- /asset_get <key> — проверить ассет\n"
        "- /asset_delete <key> — удалить ассет\n"
        "\n"
        "Deep link: t.me/<bot>?start=admin"
    )


async def send_asset_or_text(bot: Bot, db: Database, chat_id: int, asset_key: str, text: str) -> None:
    asset = await db.get_asset(key=asset_key)
    if not asset:
        await bot.send_message(chat_id, text)
        return
    tg_type = asset["tg_type"]
    file_id = asset["tg_file_id"]
    if tg_type == "photo":
        await bot.send_photo(chat_id, photo=file_id, caption=text)
    elif tg_type == "animation":
        await bot.send_animation(chat_id, animation=file_id, caption=text)
    elif tg_type == "document":
        await bot.send_document(chat_id, document=file_id, caption=text)
    else:
        await bot.send_message(chat_id, text)


async def start_run(db: Database, *, user: Any, scenario: str) -> tuple[str, dict[str, Any]]:
    await db.upsert_user(user)
    await db.cancel_active_runs(user_id=int(user.id), scenario=scenario)  # type: ignore[arg-type]
    payload = init_run_payload(scenario)  # type: ignore[arg-type]
    run = await db.create_run(user_id=int(user.id), scenario=scenario, state=f"{scenario}.start", payload=payload)  # type: ignore[arg-type]
    await db.log_event(user_id=int(user.id), run_id=run.run_id, event_type="start", payload={"scenario": scenario})
    log_human(user=user, scenario=scenario, run_id=run.run_id, state=run.state, msg="Старт сценария")
    return run.run_id, payload


@router.message(Command("start"))
async def cmd_start(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Any) -> None:
    args = (command.args or "").strip().lower()

    # If admin starts the bot "normally" (without deep-link), show admin menu.
    if is_admin(cfg, int(message.from_user.id)) and (not args):
        await _send_admin_menu(message)
        log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg="Админ /start без параметра: показано админ-меню")
        return

    if args == "admin":
        if not is_admin(cfg, int(message.from_user.id)):  # type: ignore[union-attr]
            await message.answer("⛔️ Доступ запрещён.")
            log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg="Попытка входа в админку: отказано")
            return
        await _send_admin_menu(message)
        log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg="Вход в админку")
        return

    if args not in {"seva", "anya"}:
        # For admin, treat unknown params as admin start as well (handy for testing).
        if is_admin(cfg, int(message.from_user.id)):
            await _send_admin_menu(message)
            log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg=f"Админ /start с неизвестным args='{args}': показано админ-меню")
            return
        await message.answer("Пожалуйста, запусти меня через QR-код на ёлке 🙂")
        log_human(user=message.from_user, scenario=None, run_id=None, state=None, msg=f"/start с неизвестным args='{args}'")
        return

    scenario = args
    run_id, _payload = await start_run(db, user=message.from_user, scenario=scenario)

    if scenario == "seva":
        await typing(bot, message.chat.id, rand_delay(2.5, 4.0))
        await send_asset_or_text(
            bot,
            db,
            message.chat.id,
            "start.seva",
            "Личность идентифицирована: Сева.\n"
            'Уровень доступа: "Наследник престола".\n\n'
            "Запускаю протокол разблокировки подарков на 2026 год…",
        )
        await typing(bot, message.chat.id, rand_delay(2.0, 3.5))
        await bot.send_message(
            message.chat.id,
            "Система обнаружила избыток энергии.\n\n"
            "Калибровка:\n"
            "- коснись кончиком носа самого маленького шара на ёлке\n"
            "- нажми кнопку ниже",
            reply_markup=kb_single_button("✅ Калибровка завершена", f"seva:{run_id}:calib"),
        )
        await db.update_run(run_id=run_id, state="seva.task1")
        log_human(user=message.from_user, scenario="seva", run_id=run_id, state="seva.task1", msg="Задание 1 отправлено (калибровка)")
        return

    if scenario == "anya":
        await typing(bot, message.chat.id, rand_delay(2.5, 4.0))
        await send_asset_or_text(
            bot,
            db,
            message.chat.id,
            "start.anya",
            'Добро пожаловать, Анна.\n'
            'Система "Family Concierge" готова к выдаче ваших привилегий на 2026 год.\n'
            "Начинаю сканирование уровня счастья...",
        )
        await typing(bot, message.chat.id, rand_delay(2.0, 3.5))
        await bot.send_message(
            message.chat.id,
            "Для разблокировки базы данных требуется подтверждение любви.\n"
            "Задание: Подойди к Лёхе, обними его на 10 секунд и нажми кнопку 💞",
            reply_markup=kb_single_button("💞 Синхронизация завершена", f"anya:{run_id}:sync"),
        )
        await db.update_run(run_id=run_id, state="anya.task1")
        log_human(user=message.from_user, scenario="anya", run_id=run_id, state="anya.task1", msg="Задание 1 отправлено (синхронизация)")
        return


@router.message(Command("restart"))
async def cmd_restart(message: Message, bot: Bot) -> None:
    await message.answer("Перезапуск: просто нажми свой QR ещё раз (или /start seva /start anya).")


@router.callback_query(F.data.startswith("seva:"))
async def cb_seva(query: CallbackQuery, bot: Bot, db: Database) -> None:
    # format: seva:<run_id>:<action>[:<arg>]
    parts = (query.data or "").split(":")
    if len(parts) < 3:
        await query.answer("Ошибка.")
        return
    _prefix, run_id, action, *rest = parts
    user_id = int(query.from_user.id)

    run = await db.get_active_run(user_id=user_id, scenario="seva")
    if not run or run.run_id != run_id:
        await query.answer("Старая кнопка 🙂 Запусти заново через QR.")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state=None, msg=f"Нажата старая кнопка action={action}")
        return

    if action == "calib" and run.state == "seva.task1":
        await query.answer("Принято.")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        await db.log_event(user_id=user_id, run_id=run_id, event_type="button", payload={"action": "calib"})
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state=run.state, msg="Калибровка подтверждена")

        await typing(bot, query.message.chat.id, rand_delay(2.0, 3.5))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Мини-квест №2: Новогодний стих.\n\n"
            "Расскажи любой короткий стишок (хоть 2 строчки).\n"
            "Я, конечно, не услышу, но буду строго верить.",
            reply_markup=kb_single_button("📜 Рассказал(а) стих", f"seva:{run_id}:poem"),
        )
        await db.update_run(run_id=run_id, state="seva.poem")
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state="seva.poem", msg="Задание 2 отправлено (стих)")
        return

    if action == "poem" and run.state == "seva.poem":
        await query.answer("Принято.")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        await db.log_event(user_id=user_id, run_id=run_id, event_type="button", payload={"action": "poem"})
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state=run.state, msg="Стих подтверждён")

        await typing(bot, query.message.chat.id, rand_delay(1.8, 3.0))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Сканирование навыков завершено.\n\n"
            "Выбери режим выдачи лута:",
            reply_markup=kb_options(
                [
                    ("Тихо и загадочно", f"seva:{run_id}:mode:stealth"),
                    ("Быстро и мощно", f"seva:{run_id}:mode:turbo"),
                    ("Я сам решу", f"seva:{run_id}:mode:me"),
                ]
            ),
        )
        await db.update_run(run_id=run_id, state="seva.mode")
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state="seva.mode", msg="Задание 3 отправлено (режим)")
        return

    if action == "mode" and run.state == "seva.mode":
        await query.answer("Ответ принят.")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        picked = (rest[0] if rest else None)
        await db.log_event(user_id=user_id, run_id=run_id, event_type="mode", payload={"mode": picked})
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state=run.state, msg=f"Выбран режим: {picked}")

        await typing(bot, query.message.chat.id, rand_delay(2.5, 4.0))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Принято.\n\n"
            "Аналитика подтверждает: потенциал имеется.\n"
            "Переходим к проверке футбольного IQ.",
        )

        await typing(bot, query.message.chat.id, rand_delay(1.8, 3.0))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Футбольный IQ:\n"
            "кто должен получить следующий Золотой Мяч?",
            reply_markup=kb_options(
                [
                    ("Месси", f"seva:{run_id}:quiz:messy"),
                    ("Роналду", f"seva:{run_id}:quiz:ronaldo"),
                    ("Я сам!", f"seva:{run_id}:quiz:me"),
                ]
            ),
        )
        await db.update_run(run_id=run_id, state="seva.quiz")
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state="seva.quiz", msg="Задание 4 отправлено (квиз)")
        return

    if action == "quiz" and run.state == "seva.quiz":
        await query.answer("Ответ принят.")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        answer = (rest[0] if rest else None)
        await db.log_event(user_id=user_id, run_id=run_id, event_type="quiz_answer", payload={"answer": answer})
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state=run.state, msg=f"Ответ квиза: {answer}")

        await typing(bot, query.message.chat.id, rand_delay(1.8, 3.0))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Ответ записан.\n\n"
            "Доступ к распаковке открыт.",
        )
        await typing(bot, query.message.chat.id, rand_delay(1.2, 2.0))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Распаковка запущена.\n"
            "Нажимай, чтобы открыть следующий лутбокс:",
            reply_markup=kb_single_button("🎁 Открыть следующий", f"open:{run_id}"),
        )
        await db.update_run(run_id=run_id, state="seva.loot")
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state="seva.loot", msg="Распаковка началась")
        return

    await query.answer("Не по сценарию 🙂")
    log_human(user=query.from_user, scenario="seva", run_id=run_id, state=run.state, msg=f"Нажата кнопка не по сценарию action={action}")


@router.callback_query(F.data.startswith("anya:"))
async def cb_anya(query: CallbackQuery, bot: Bot, db: Database) -> None:
    # format: anya:<run_id>:<action>[:<arg>]
    parts = (query.data or "").split(":")
    if len(parts) < 3:
        await query.answer("Ошибка.")
        return
    _prefix, run_id, action, *rest = parts
    user_id = int(query.from_user.id)

    run = await db.get_active_run(user_id=user_id, scenario="anya")
    if not run or run.run_id != run_id:
        await query.answer("Старая кнопка 🙂 Запусти заново через QR.")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        log_human(user=query.from_user, scenario="anya", run_id=run_id, state=None, msg=f"Нажата старая кнопка action={action}")
        return

    if action == "sync" and run.state == "anya.task1":
        await query.answer("Синхронизация…")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        await db.log_event(user_id=user_id, run_id=run_id, event_type="button", payload={"action": "sync"})
        log_human(user=query.from_user, scenario="anya", run_id=run_id, state=run.state, msg="Синхронизация подтверждена")

        await typing(bot, query.message.chat.id, rand_delay(2.0, 3.5))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Выберите режим, в котором вы планируете провести лето 2026:",
            reply_markup=kb_options(
                [
                    ("А — Фото в новом купальнике", f"anya:{run_id}:mood:a"),
                    ("Б — Белое вино и шум прибоя", f"anya:{run_id}:mood:b"),
                ]
            ),
        )
        await db.update_run(run_id=run_id, state="anya.mood")
        log_human(user=query.from_user, scenario="anya", run_id=run_id, state="anya.mood", msg="Выбор настроения отправлен")
        return

    if action == "mood" and run.state == "anya.mood":
        mood = rest[0] if rest else None
        await query.answer("Принято.")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        await db.log_event(user_id=user_id, run_id=run_id, event_type="mood", payload={"mood": mood})
        log_human(user=query.from_user, scenario="anya", run_id=run_id, state=run.state, msg=f"Выбрано настроение: {mood}")

        payload = dict(run.payload)
        payload["mood"] = mood
        await db.update_run(run_id=run_id, payload=payload)

        await typing(bot, query.message.chat.id, rand_delay(2.0, 3.5))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Идеальный выбор. Бронирую слоты в календаре…",
        )
        await typing(bot, query.message.chat.id, rand_delay(1.2, 2.0))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Распаковка запущена. Нажимайте, чтобы открыть следующий подарок:",
            reply_markup=kb_single_button("🎁 Открыть следующий", f"open:{run_id}"),
        )
        await db.update_run(run_id=run_id, state="anya.loot")
        log_human(user=query.from_user, scenario="anya", run_id=run_id, state="anya.loot", msg="Распаковка началась")
        return

    await query.answer("Не по сценарию 🙂")
    log_human(user=query.from_user, scenario="anya", run_id=run_id, state=run.state, msg=f"Нажата кнопка не по сценарию action={action}")


@router.callback_query(F.data.startswith("boss:"))
async def cb_boss(query: CallbackQuery, bot: Bot, db: Database) -> None:
    # boss:<run_id>
    parts = (query.data or "").split(":")
    if len(parts) != 2:
        await query.answer("Ошибка.")
        return
    _prefix, run_id = parts
    user_id = int(query.from_user.id)

    run = await db.get_active_run(user_id=user_id, scenario="seva")
    if not run or run.run_id != run_id:
        await query.answer("Старая кнопка 🙂")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        log_human(user=query.from_user, scenario="seva", run_id=run_id, state=None, msg="Нажата старая кнопка босса")
        return

    if query.message:
        await query.message.edit_reply_markup(reply_markup=None)

    await query.answer("Датчик сработал ✅")
    await db.log_event(user_id=user_id, run_id=run_id, event_type="button", payload={"action": "boss"})
    log_human(user=query.from_user, scenario="seva", run_id=run_id, state=run.state, msg="Босс пройден (крик подтверждён)")

    await typing(bot, query.message.chat.id, rand_delay(1.5, 2.5))  # type: ignore[union-attr]
    await bot.send_message(query.message.chat.id, "🔥 Доступ к легендарному луту открыт.")  # type: ignore[union-attr]
    await bot.send_message(
        query.message.chat.id,  # type: ignore[union-attr]
        "Открываем легендарки:",
        reply_markup=kb_single_button("🏆 Открыть легендарный", f"open:{run_id}"),
    )
    await db.update_run(run_id=run_id, state="seva.loot")
    log_human(user=query.from_user, scenario="seva", run_id=run_id, state="seva.loot", msg="Открыт доступ к легендаркам (возврат в распаковку)")


@router.callback_query(F.data.startswith("open:"))
async def cb_open_next(query: CallbackQuery, bot: Bot, db: Database) -> None:
    # open:<run_id>
    parts = (query.data or "").split(":")
    if len(parts) != 2:
        await query.answer("Ошибка.")
        return
    _prefix, run_id = parts
    user_id = int(query.from_user.id)

    # Determine scenario by checking active runs.
    run = await db.get_active_run(user_id=user_id, scenario="seva")
    if not run:
        run = await db.get_active_run(user_id=user_id, scenario="anya")
    if not run or run.run_id != run_id:
        await query.answer("Старая кнопка 🙂")
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
        log_human(user=query.from_user, scenario=None, run_id=run_id, state=None, msg="Нажата старая кнопка распаковки")
        return

    if run.state not in {"seva.loot", "anya.loot"}:
        await query.answer("Пока рано 🙂")
        log_human(user=query.from_user, scenario=run.scenario, run_id=run_id, state=run.state, msg="Нажата кнопка 'Открыть следующий' не в стадии loot")
        return

    await query.answer("Открываем…")
    if query.message:
        await query.message.edit_reply_markup(reply_markup=None)

    payload = dict(run.payload)
    queue: list[str] = list(payload.get("queue") or [])
    idx = int(payload.get("idx") or 0)

    if idx >= len(queue):
        await bot.send_message(query.message.chat.id, "Похоже, всё уже открыто 🙂")  # type: ignore[union-attr]
        log_human(user=query.from_user, scenario=run.scenario, run_id=run_id, state=run.state, msg="Очередь распаковки уже завершена")
        return

    token = queue[idx]
    payload["idx"] = idx + 1
    log_human(user=query.from_user, scenario=run.scenario, run_id=run_id, state=run.state, msg=f"Открыт следующий элемент очереди: {token}")

    # Fun fake errors
    if token in COUPONS_BY_ID and chance(0.25):
        if run.scenario == "seva":
            joke = random.choice(
                [
                    "⚠️ Античит: обнаружено слишком много радости…",
                    "⏳ Синхронизация с серверами батиного бюджета…",
                    "🧯 Осторожно: уровень крутости зашкаливает…",
                ]
            )
        else:
            joke = random.choice(
                [
                    "💳 Недостаточно средств на карте мужа… ШУТКА! Всё одобрено.",
                    "🧊 Сервер перегружен из‑за веса будущих покупок…",
                    "✨ Обнаружен повышенный уровень счастья. Пытаюсь не завидовать…",
                ]
            )
        await typing(bot, query.message.chat.id, rand_delay(1.2, 2.2))  # type: ignore[union-attr]
        await bot.send_message(query.message.chat.id, joke)  # type: ignore[union-attr]

    # Control tokens
    if token == "__pause_t2__":
        await typing(bot, query.message.chat.id, rand_delay(2.0, 3.5))  # type: ignore[union-attr]
        if run.scenario == "seva":
            await bot.send_message(
                query.message.chat.id,  # type: ignore[union-attr]
                "Пауза.\n\n"
                "Система нагревается…\n"
                "Обнаружены объекты повышенной ценности.",
            )
        else:
            await bot.send_message(
                query.message.chat.id,  # type: ignore[union-attr]
                "Пауза.\n\n"
                "Кажется, сервер перегружен из‑за веса ваших будущих покупок…",
            )
        log_human(user=query.from_user, scenario=run.scenario, run_id=run_id, state=run.state, msg="Переход к тиру 2 (пауза)")
    elif token == "__boss__":
        await typing(bot, query.message.chat.id, rand_delay(2.0, 3.5))  # type: ignore[union-attr]
        await bot.send_message(
            query.message.chat.id,  # type: ignore[union-attr]
            "Внимание.\n"
            "Критическая ошибка доступа.\n\n"
            'Чтобы получить главный лут, нужно громко крикнуть: "ПАПА — ЛУЧШИЙ!".\n'
            "Датчик звука сработает (я серьёзно, я слушаю через микрофон телефона!).",
            reply_markup=kb_single_button("📣 Я КРИКНУЛ!", f"boss:{run_id}"),
        )
        await db.update_run(run_id=run_id, payload=payload, state="seva.boss")
        log_human(user=query.from_user, scenario=run.scenario, run_id=run_id, state="seva.boss", msg="Босс-этап: ждём подтверждение крика")
        return
    elif token == "__anya_ufo__":
        await typing(bot, query.message.chat.id, rand_delay(2.0, 3.5))  # type: ignore[union-attr]
        await bot.send_message(query.message.chat.id, "Обнаружен неопознанный летающий объект...")  # type: ignore[union-attr]
        await typing(bot, query.message.chat.id, rand_delay(1.0, 2.0))  # type: ignore[union-attr]
        await bot.send_message(query.message.chat.id, "Это самолёт в сторону Индийского океана ✈️")  # type: ignore[union-attr]
        log_human(user=query.from_user, scenario=run.scenario, run_id=run_id, state=run.state, msg="Сцена перед главным призом (самолёт/НЛО)")
    elif token == "__final__":
        await typing(bot, query.message.chat.id, rand_delay(1.2, 2.2))  # type: ignore[union-attr]
        await bot.send_message(query.message.chat.id, format_summary(payload))  # type: ignore[union-attr]
        await db.update_run(run_id=run_id, payload=payload, state=f"{run.scenario}.done")
        await db.finish_run(run_id=run_id)
        await db.log_event(user_id=user_id, run_id=run_id, event_type="finish", payload={})
        log_human(user=query.from_user, scenario=run.scenario, run_id=run_id, state=f"{run.scenario}.done", msg="Финал: отправлен итоговый список купонов, прогон завершён")
        return
    else:
        # Coupon
        coupon = COUPONS_BY_ID.get(token)
        if coupon:
            # Each coupon type drops only once; for multi-use coupons we grant all uses at once.
            payload = register_award(payload, token, amount=coupon.count)
            await db.log_event(
                user_id=user_id,
                run_id=run_id,
                event_type="award",
                payload={"coupon_id": token, "uses": coupon.count},
            )

            total = coupon.count
            suffix = f" ×{total}" if total > 1 else ""
            log_human(
                user=query.from_user,
                scenario=run.scenario,
                run_id=run_id,
                state=run.state,
                msg=f"Выдан купон: {coupon.title}{suffix}",
            )

            await typing(bot, query.message.chat.id, rand_delay(2.0, 3.0))  # type: ignore[union-attr]
            await send_asset_or_text(
                bot,
                db,
                query.message.chat.id,  # type: ignore[union-attr]
                coupon.asset_key,
                f"🎫 {coupon.title}{suffix}\n{coupon.description}",
            )
        else:
            await bot.send_message(query.message.chat.id, f"🎁 {token}")  # type: ignore[union-attr]

    await db.update_run(run_id=run_id, payload=payload)

    # Re-render next button (unless we're in boss state, which returns earlier)
    await bot.send_message(
        query.message.chat.id,  # type: ignore[union-attr]
        "Дальше?",
        reply_markup=kb_single_button("🎁 Открыть следующий", f"open:{run_id}"),
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message, db: Database, cfg: Any) -> None:
    if not is_admin(cfg, int(message.from_user.id)):  # type: ignore[union-attr]
        await message.answer("⛔️ Доступ запрещён.")
        return
    rows = await db.list_latest_progress()
    if not rows:
        await message.answer("Пока пусто.")
        log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg="/stats: пусто")
        return
    lines = ["📊 Статус участников (последний прогон):"]
    for r in rows:
        name = r.get("first_name") or r.get("username") or str(r.get("user_id"))
        scenario = r.get("scenario")
        state = r.get("state")
        finished = "✅" if r.get("finished_at") else ("🚫" if r.get("cancelled_at") else "⏳")
        lines.append(f"- {finished} {name} — {scenario} — {state}")
    await message.answer("\n".join(lines))
    log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg=f"/stats: выдано строк={len(rows)}")


@router.message(Command("reset"))
async def cmd_reset(message: Message, command: CommandObject, db: Database, cfg: Any) -> None:
    if not is_admin(cfg, int(message.from_user.id)):  # type: ignore[union-attr]
        await message.answer("⛔️ Доступ запрещён.")
        return
    raw = (command.args or "").strip()
    if not raw:
        await message.answer("Использование: /reset <user_id>")
        return
    try:
        uid = int(raw)
    except ValueError:
        await message.answer("user_id должен быть числом.")
        return
    # cancel both scenarios for safety
    await db.cancel_active_runs(user_id=uid, scenario="seva")
    await db.cancel_active_runs(user_id=uid, scenario="anya")
    await message.answer(f"✅ Активные прогоны пользователя {uid} отменены.")
    log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg=f"/reset: отменены прогоны user_id={uid}")


@router.message(Command("asset_save"))
async def cmd_asset_save(message: Message, command: CommandObject, db: Database, cfg: Any) -> None:
    if not is_admin(cfg, int(message.from_user.id)):  # type: ignore[union-attr]
        await message.answer("⛔️ Доступ запрещён.")
        return
    key = (command.args or "").strip()
    if not key:
        await message.answer("Использование: /asset_save <key> (ответом на сообщение с фото/гиф)")
        return
    if not message.reply_to_message:
        await message.answer("Нужно ответить командой на сообщение с картинкой/гифкой.")
        return

    src = message.reply_to_message
    tg_type = None
    file_id = None
    if src.photo:
        tg_type = "photo"
        file_id = src.photo[-1].file_id
    elif src.animation:
        tg_type = "animation"
        file_id = src.animation.file_id
    elif src.document:
        tg_type = "document"
        file_id = src.document.file_id

    if not tg_type or not file_id:
        await message.answer("Не нашёл медиа в сообщении. Нужны photo/animation/document.")
        return

    await db.upsert_asset(key=key, tg_file_id=file_id, tg_type=tg_type)
    await message.answer(f"✅ Сохранил ассет <code>{key}</code> как <b>{tg_type}</b>.", parse_mode="HTML")
    log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg=f"Сохранён ассет key='{key}' type={tg_type}")


@router.message(Command("asset_get"))
async def cmd_asset_get(message: Message, command: CommandObject, bot: Bot, db: Database, cfg: Any) -> None:
    if not is_admin(cfg, int(message.from_user.id)):  # type: ignore[union-attr]
        await message.answer("⛔️ Доступ запрещён.")
        return
    key = (command.args or "").strip()
    if not key:
        await message.answer("Использование: /asset_get <key>")
        return
    await send_asset_or_text(bot, db, message.chat.id, key, f"🔎 Проверка ассета: {key}")
    log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg=f"/asset_get key='{key}'")


@router.message(Command("asset_delete"))
async def cmd_asset_delete(message: Message, command: CommandObject, db: Database, cfg: Any) -> None:
    if not is_admin(cfg, int(message.from_user.id)):  # type: ignore[union-attr]
        await message.answer("⛔️ Доступ запрещён.")
        return
    key = (command.args or "").strip()
    if not key:
        await message.answer("Использование: /asset_delete <key>")
        return
    deleted = await db.delete_asset(key=key)
    if deleted:
        await message.answer(f"🗑 Удалил ассет <code>{key}</code>.", parse_mode="HTML")
        log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg=f"/asset_delete: удалён key='{key}'")
    else:
        await message.answer(f"Не найден ассет <code>{key}</code>.", parse_mode="HTML")
        log_human(user=message.from_user, scenario="admin", run_id=None, state=None, msg=f"/asset_delete: не найден key='{key}'")


async def main() -> None:
    cfg = load_config()
    logging.basicConfig(level=getattr(logging, cfg.log_level.upper(), logging.INFO))

    db = Database(cfg.db_path)
    await db.connect()
    await db.init_schema()

    # More forgiving HTTP timeouts (helpful on flaky networks/VPN)
    session = AiohttpSession(timeout=60)
    bot = Bot(token=cfg.bot_token, session=session)
    dp = Dispatcher()

    # Make DB/config available in handlers
    dp["db"] = db
    dp["cfg"] = cfg

    dp.include_router(router)

    try:
        # If Telegram API is temporarily unreachable, don't crash — retry.
        while True:
            try:
                await dp.start_polling(bot, db=db, cfg=cfg)
                break
            except TelegramNetworkError as e:
                logger.error("Telegram API недоступен (%s). Повтор через 5 секунд…", e)
                await asyncio.sleep(5)
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())


