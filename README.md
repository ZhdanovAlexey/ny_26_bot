## Family New Year Quest 2026 — Telegram bot (aiogram)

Интерактивный Telegram-бот для семейного новогоднего квеста и розыгрыша подарков (купонов).

Идея: участник сканирует QR на ёлке → попадает в “свой” сценарий → проходит шуточные мини-задания → открывает лутбоксы → получает купоны (с картинками) + итоговый список для скрина.


### Deep links (для QR)

- **Сева**: `t.me/<bot_name>?start=seva`
- **Аня**: `t.me/<bot_name>?start=anya`
- **Админ**: `t.me/<bot_name>?start=admin`

### Что умеет бот

- **2 отдельных сценария**: `seva` и `anya` (через deep-link).
- **Мини-задания** на inline-кнопках (одноразовые, кнопки исчезают после нажатия).
- **Распаковка лутбоксов**: купоны выдаются по одному через кнопку “Открыть следующий” (приятный темп и “вау-эффект”).
- **Купоны с кратностью**: каждый тип купона выпадает 1 раз, но отображает `×N` (например `×3`).
- **Typing / паузы**: имитация “живого” общения и драматургии.
- **Финальный итог**: одно сообщение со списком всех купонов (удобно для скрина).
- **Админка**: статистика прогресса, сброс прогонов, загрузка/замена/удаление ассетов.

### Пример карточки купона

![Пример купона: Мужской поход в баню](docs/images/sample_seva_bath.jpg)

### Что хранится где

- **Прогресс, прогоны, статистика, file_id картинок**: `SQLite` (файл `DB_PATH`, по умолчанию `/data/app.db`)
- **В Docker** база лежит в volume (`/data`), поэтому не теряется при перезапуске контейнера.
- **Картинки купонов**: бот хранит Telegram `file_id` в таблице `assets` и отправляет по `file_id`.

### Как устроены картинки (assets)

Мы не храним картинки в контейнере. Вместо этого:

1) админ отправляет боту изображение (photo/animation/document)
2) сохраняет его под ключом через `/asset_save <key>`
3) бот сохраняет `file_id` в SQLite и дальше отправляет медиа по `file_id`

Плюсы: деплой простой, ничего не нужно копировать на сервер, ассеты можно быстро менять.

### Переменные окружения

Скопируй `example.env` в `.env` и заполни:

- **BOT_TOKEN**: токен бота
- **ADMIN_USER_IDS**: id админов через запятую (например `111,222`)
- **DB_PATH**: путь к sqlite (в docker-compose уже ок)

### Как удобно посмотреть БД (SQLite)

База — это файл `app.db` (в Docker лежит в volume и монтируется как `/data/app.db`).

- Скопировать БД из Docker к себе в проект (в `./data/app.db`):

```bash
./scripts/pull_db.sh
```

- Сделать читаемый SQL-дамп (в `./data/dump.sql`):

```bash
./scripts/dump_db.sh
```

Дальше можно открыть `data/app.db` любым удобным просмотрщиком (например расширением **SQLite** в IDE) или просто просматривать `data/dump.sql` как обычный текст.

### Локальный запуск (разработка)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp example.env .env
python scripts/init_db.py
python -m bot.main
```

### Локальная проверка deep-links

- `https://t.me/<bot_name>?start=seva`
- `https://t.me/<bot_name>?start=anya`
- `https://t.me/<bot_name>?start=admin`

### Если при старте Timeout / TelegramNetworkError

Это значит, что машина не может достучаться до Telegram API (`api.telegram.org`).
Проверь:

- токен в `.env` (BOT_TOKEN)
- VPN/прокси/фаервол (часто блокирует Python)
- доступность API командой:

```bash
curl -sS "https://api.telegram.org/bot<YOUR_TOKEN>/getMe"
```

### Запуск на сервере в Docker

```bash
cp example.env .env
docker compose up -d --build
```

Полезно:

- логи: `docker compose logs -f bot`
- статус: `docker compose ps`
- перезапуск: `docker compose restart bot`
- не делай `docker compose down -v`, если не хочешь удалить БД/ассеты (они лежат в volume)

### Загрузка картинок купонов (file_id)

1) Зайди админом (или просто `/start`, если твой user_id в `ADMIN_USER_IDS`).
2) Отправь боту фото/гифку (купона).
3) Ответь на это сообщение командой:

```bash
/asset_save coupon.seva.mcd
```

Заменить ассет: отправь новую картинку и снова сделай `/asset_save` с тем же ключом.

Удалить ассет:

```bash
/asset_delete coupon.seva.mcd
```

Ключи ассетов:

- Стартовые:
  - `start.seva`
  - `start.anya`
- Купоны Севы:
  - `coupon.seva.time`
  - `coupon.seva.bath`
  - `coupon.seva.gamer`
  - `coupon.seva.my_game`
  - `coupon.seva.mcd`
  - `coupon.seva.cinema`
  - `coupon.seva.cash_5k`
  - `coupon.seva.rpl`
  - `coupon.seva.skip_school`
  - `coupon.seva.karting`
- Купоны Ани:
  - `coupon.anya.kitchenaid`
  - `coupon.anya.iphone`
  - `coupon.anya.maldives`
  - `coupon.anya.friends`
  - `coupon.anya.meladze`
  - `coupon.anya.restaurant`
  - `coupon.anya.spa`
  - `coupon.anya.shop_50k`
  - `coupon.anya.morning`

Проверить отправку ассета:

```bash
/asset_get coupon.seva.mcd
```

### Админ-команды

- **/stats** — статус (кто где)
- **/reset <user_id>** — отменить активные прогоны пользователя
- **/asset_save <key>** — сохранить/заменить ассет (ответом на сообщение с медиа)
- **/asset_get <key>** — проверить ассет (бот отправит картинку/текст)
- **/asset_delete <key>** — удалить ассет


