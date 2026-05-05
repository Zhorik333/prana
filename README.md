# Prana Pizza Bot

Telegram бот для бронирования времени получения пиццы.

## Возможности

Клиент:
- бронирует один или несколько слотов подряд;
- максимум 5 слотов подряд;
- видит только время, без даты;
- может отменить свою бронь;
- может выбрать язык: русский, English, Srpski;
- может читать отзывы;
- может оставить отзыв после выполнения заказа админом.

Админ-группа:
- создаёт слоты на дату;
- выбирает активную дату для клиентов;
- смотрит занятые слоты;
- отмечает заказ выполненным;
- отменяет бронь;
- очищает слоты и брони;
- делает рассылку;
- меняет приветствие;
- смотрит отзывы.

## Установка локально

```bash
cd /mnt/d/bot_vibe
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Заполни `.env`:

```env
BOT_TOKEN=токен_бота
ADMIN_CHAT_ID=id_админ_группы
DATABASE_URL=postgresql://bot_user:bot_password@127.0.0.1:5432/bot_vibe
```

## Запуск

```bash
cd /mnt/d/bot_vibe
source .venv/bin/activate
python -m bot.main
```

## Админ-команды

```text
/chatid
/generate 2026-05-06 10
/generate 2026-05-06 10 14:00 19:00
/sethours 14:00 19:00
/set_active_date 2026-05-06
/active_date
/booked 2026-05-06
/clear_all_slot 2026-05-07
/clear_bookings 2026-05-07
/cleanup_old
/broadcast Текст сообщения
/setwelcome Новый текст приветствия
/reviews
```

## Проверка

```bash
python3 -m compileall bot tests
python3 -m unittest discover -s tests -v
```
