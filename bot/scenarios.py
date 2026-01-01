from __future__ import annotations

import random
from typing import Any, Literal

from bot.content import ANYA_COUPONS, COUPONS_BY_ID, SEVA_COUPONS


Scenario = Literal["seva", "anya"]

def build_loot_queue(scenario: Scenario) -> list[str]:
    """
    Returns a queue of tokens:
    - coupon_id (e.g. "seva.mcd")
    - control tokens:
        "__pause_t2__"
        "__boss__"
        "__anya_ufo__"
        "__final__"
    """
    if scenario == "seva":
        # Each coupon type appears only once in the loot queue.
        tier1 = [
            "seva.mcd",
            "seva.bath",
            "seva.cinema",
        ]
        random.shuffle(tier1)

        tier2 = [
            "seva.time",
            "seva.gamer",
            "seva.my_game",
            "seva.cash_5k",
            "seva.skip_school",
        ]
        random.shuffle(tier2)

        tier3 = [
            "seva.rpl",
            "seva.karting",
        ]
        random.shuffle(tier3)

        return tier1 + ["__pause_t2__"] + tier2 + ["__boss__"] + tier3 + ["__final__"]

    if scenario == "anya":
        tier1 = [
            "anya.spa",
            "anya.restaurant",
            "anya.meladze",
            "anya.morning",
        ]
        random.shuffle(tier1)

        tier2 = [
            "anya.kitchenaid",
            "anya.friends",
            "anya.shop_50k",
        ]
        random.shuffle(tier2)

        tier3 = ["__anya_ufo__", "anya.maldives", "anya.iphone"]
        return tier1 + ["__pause_t2__"] + tier2 + tier3 + ["__final__"]

    raise ValueError(f"Unknown scenario: {scenario}")


def init_run_payload(scenario: Scenario) -> dict[str, Any]:
    # A tiny "fake personalization" that only affects text tone later if needed.
    if scenario == "seva":
        style = random.choice(["агрессия", "гений", "хаос"])
    else:
        style = random.choice(["премиум", "забота", "ирония"])

    return {
        "queue": build_loot_queue(scenario),
        "idx": 0,
        "awarded": {},  # coupon_id -> int
        "style": style,
        "mood": None,  # for anya
    }

def register_award(payload: dict[str, Any], coupon_id: str, amount: int = 1) -> dict[str, Any]:
    awarded = dict(payload.get("awarded") or {})
    awarded[coupon_id] = int(awarded.get(coupon_id, 0)) + int(amount)
    payload = dict(payload)
    payload["awarded"] = awarded
    return payload


def format_summary(payload: dict[str, Any]) -> str:
    awarded: dict[str, Any] = payload.get("awarded") or {}
    lines: list[str] = ["🎉 Итоговый список купонов 2026:"]
    for coupon_id, cnt in sorted(awarded.items(), key=lambda x: x[0]):
        c = COUPONS_BY_ID.get(coupon_id)
        if not c:
            continue
        if int(cnt) <= 1:
            lines.append(f"— {c.title}")
        else:
            lines.append(f"— {c.title} ×{int(cnt)}")
    return "\n".join(lines)


