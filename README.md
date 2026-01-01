## Family New Year Quest 2026 — Telegram bot (aiogram)

Интерактивный бот с двумя сценариями по deep-link:

- **Сева**: `t.me/<bot_name>?start=seva`
- **Аня**: `t.me/<bot_name>?start=anya`
- **Админ**: `t.me/<bot_name>?start=admin`

### Что хранится где

- **Прогресс, прогоны, статистика, file_id картинок**: `SQLite` (файл `DB_PATH`, по умолчанию `/data/app.db`)
- **В Docker** база лежит в volume (`/data`), поэтому не теряется при перезапуске контейнера.
- **Картинки купонов**: бот хранит Telegram `file_id` в таблице `assets` и отправляет по `file_id`.

### Переменные окружения

Скопируй `example.env` в `.env` и заполни:

- **BOT_TOKEN**: токен бота
- **ADMIN_USER_IDS**: id админов через запятую (например `111,222`)
- **DB_PATH**: путь к sqlite (в docker-compose уже ок)

### Локальный запуск (разработка)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp example.env .env
python scripts/init_db.py
python -m bot.main
```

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

### Загрузка картинок купонов (file_id)

1) Направь боту фото/гифку (купона).
2) Ответь на это сообщение командой:

```bash
/asset_save coupon.seva.mcd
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
- **/asset_delete <key>** — удалить ассет (если хочешь загрузить временную картинку, а потом заменить)


