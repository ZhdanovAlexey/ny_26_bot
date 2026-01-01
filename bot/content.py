from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


Scenario = Literal["seva", "anya"]
Tier = Literal[1, 2, 3]


@dataclass(frozen=True)
class Coupon:
    coupon_id: str
    scenario: Scenario
    title: str
    description: str
    count: int
    tier: Tier
    asset_key: str


SEVA_COUPONS: list[Coupon] = [
    Coupon(
        coupon_id="seva.time",
        scenario="seva",
        title="Властелин времени",
        description="Лечь спать, когда захочу — 1 раз.",
        count=1,
        tier=2,
        asset_key="coupon.seva.time",
    ),
    Coupon(
        coupon_id="seva.bath",
        scenario="seva",
        title="Мужской поход в баню",
        description="3 раза. Парилка, лимонад и мужские разговоры.",
        count=3,
        tier=1,
        asset_key="coupon.seva.bath",
    ),
    Coupon(
        coupon_id="seva.gamer",
        scenario="seva",
        title="Геймерский безлимит",
        description="1 раз. Телефон/плойка без ограничений.",
        count=1,
        tier=2,
        asset_key="coupon.seva.gamer",
    ),
    Coupon(
        coupon_id="seva.my_game",
        scenario="seva",
        title="Шеф-редактор вечера",
        description="Играем в мою игру — 1 раз. Вся семья играет во что выберет Сева.",
        count=1,
        tier=2,
        asset_key="coupon.seva.my_game",
    ),
    Coupon(
        coupon_id="seva.mcd",
        scenario="seva",
        title="МакДоналдс Комбо",
        description="3 раза. Любой сет, даже самый большой.",
        count=3,
        tier=1,
        asset_key="coupon.seva.mcd",
    ),
    Coupon(
        coupon_id="seva.cinema",
        scenario="seva",
        title="Домашний кинотеатр",
        description="3 раза. Фильм Севы + попкорн, никто не ноет.",
        count=3,
        tier=1,
        asset_key="coupon.seva.cinema",
    ),
    Coupon(
        coupon_id="seva.cash_5k",
        scenario="seva",
        title="Личный бюджет",
        description="1 раз. 5 000 рублей наличными без отчёта.",
        count=1,
        tier=2,
        asset_key="coupon.seva.cash_5k",
    ),
    Coupon(
        coupon_id="seva.rpl",
        scenario="seva",
        title="Трибуна ревёт",
        description="Матч РПЛ — 1 раз. Билет на стадион.",
        count=1,
        tier=3,
        asset_key="coupon.seva.rpl",
    ),
    Coupon(
        coupon_id="seva.skip_school",
        scenario="seva",
        title="Законный прогул",
        description="1 раз. Пропустить учебный день по семейным обстоятельствам (с одобрения родителей).",
        count=1,
        tier=2,
        asset_key="coupon.seva.skip_school",
    ),
    Coupon(
        coupon_id="seva.karting",
        scenario="seva",
        title="Картинг-драйв",
        description="2 раза. Заезд на мощных картах вместе с папой.",
        count=2,
        tier=3,
        asset_key="coupon.seva.karting",
    ),
]


ANYA_COUPONS: list[Coupon] = [
    Coupon(
        coupon_id="anya.kitchenaid",
        scenario="anya",
        title="Легенда кухни",
        description="KitchenAid — 1 шт.",
        count=1,
        tier=2,
        asset_key="coupon.anya.kitchenaid",
    ),
    Coupon(
        coupon_id="anya.iphone",
        scenario="anya",
        title="Связь на максимуме",
        description="Новый iPhone — 1 шт.",
        count=1,
        tier=3,
        asset_key="coupon.anya.iphone",
    ),
    Coupon(
        coupon_id="anya.maldives",
        scenario="anya",
        title="Райский остров",
        description="Мальдивы — 1 раз. Перелёт, отель и полный релакс.",
        count=1,
        tier=3,
        asset_key="coupon.anya.maldives",
    ),
    Coupon(
        coupon_id="anya.friends",
        scenario="anya",
        title="Свободу Ане!",
        description="Туса с подругами — 1 раз. Муж берёт на себя всё.",
        count=1,
        tier=2,
        asset_key="coupon.anya.friends",
    ),
    Coupon(
        coupon_id="anya.meladze",
        scenario="anya",
        title="Голос души",
        description="Концерт Меладзе — 1 раз (или любого топового исполнителя).",
        count=1,
        tier=1,
        asset_key="coupon.anya.meladze",
    ),
    Coupon(
        coupon_id="anya.restaurant",
        scenario="anya",
        title="Гастрономический экстаз",
        description="Крутой ресторан — 1 раз. Дресс-код обязателен.",
        count=1,
        tier=1,
        asset_key="coupon.anya.restaurant",
    ),
    Coupon(
        coupon_id="anya.spa",
        scenario="anya",
        title="Полная перезагрузка",
        description="СПА — 1 раз. День релакса: массажи, бассейны, всё как надо.",
        count=1,
        tier=1,
        asset_key="coupon.anya.spa",
    ),
    Coupon(
        coupon_id="anya.shop_50k",
        scenario="anya",
        title="Шоппинг-терапия",
        description="50 000 рублей — 1 раз на личные нужды.",
        count=1,
        tier=2,
        asset_key="coupon.anya.shop_50k",
    ),
    Coupon(
        coupon_id="anya.morning",
        scenario="anya",
        title="Утро королевы",
        description="3 раза. Завтрак в постель и право не вставать до полудня.",
        count=3,
        tier=1,
        asset_key="coupon.anya.morning",
    ),
]


COUPONS_BY_ID: dict[str, Coupon] = {c.coupon_id: c for c in (SEVA_COUPONS + ANYA_COUPONS)}


