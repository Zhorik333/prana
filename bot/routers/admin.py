from __future__ import annotations

from datetime import date

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.app_context import get_config, get_pool
from bot.i18n.messages import msg, Language
from bot.keyboards.admin import admin_booking_keyboard
from bot.keyboards.client import review_button
from bot.repositories.bookings import BookingRepository
from bot.repositories.reviews import ReviewRepository
from bot.repositories.settings import SettingsRepository
from bot.repositories.slots import SlotRepository
from bot.repositories.users import UserRepository
from bot.config import parse_time

router = Router()


def is_admin_chat(message_or_callback) -> bool:
    chat = message_or_callback.message.chat if isinstance(message_or_callback, CallbackQuery) else message_or_callback.chat
    return int(chat.id) == int(get_config().admin_chat_id)


def user_label(row) -> str:
    username_value = row["username"] if "username" in row else None
    first_name_value = row["first_name"] if "first_name" in row else None
    username = f"@{username_value}" if username_value else ""
    first_name = first_name_value or "Без имени"
    return f"{first_name} {username} ID:{row['telegram_user_id']}".strip()


@router.message(Command("chatid"))
async def chat_id(message: Message) -> None:
    await message.answer(f"Chat ID: {message.chat.id}")


@router.message(Command("generate"))
async def generate_slots(message: Message) -> None:
    if not is_admin_chat(message):
        return
    parts = (message.text or "").split()
    if len(parts) not in (3, 5):
        await message.answer("Формат: /generate 2026-05-06 10 или /generate 2026-05-06 10 14:00 19:00")
        return
    config = get_config()
    settings = SettingsRepository(get_pool())
    slot_date = date.fromisoformat(parts[1])
    step = int(parts[2])
    saved_start = await settings.get("default_start_time")
    saved_end = await settings.get("default_end_time")
    start = parse_time(parts[3]) if len(parts) == 5 else (parse_time(saved_start) if saved_start else config.default_start_time)
    end = parse_time(parts[4]) if len(parts) == 5 else (parse_time(saved_end) if saved_end else config.default_end_time)
    created = await SlotRepository(get_pool()).generate_slots(slot_date, start, end, step)
    await message.answer(f"Создано новых слотов: {created}\nДата: {slot_date}\nПериод: {start:%H:%M}–{end:%H:%M}\nШаг: {step} минут")


@router.message(Command("sethours"))
async def set_hours(message: Message) -> None:
    if not is_admin_chat(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 3:
        await message.answer("Формат: /sethours 14:00 19:00")
        return
    settings = SettingsRepository(get_pool())
    await settings.set("default_start_time", parts[1])
    await settings.set("default_end_time", parts[2])
    await message.answer(f"Рабочее время сохранено: {parts[1]}–{parts[2]}\nДля генерации можно также указывать время прямо в /generate.")


@router.message(Command("set_active_date"))
async def set_active_date(message: Message) -> None:
    if not is_admin_chat(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 2:
        await message.answer("Формат: /set_active_date 2026-05-06")
        return
    active = date.fromisoformat(parts[1])
    await SettingsRepository(get_pool()).set_active_date(active)
    await message.answer(f"Активная дата для клиентов: {active}")


@router.message(Command("active_date"))
async def active_date(message: Message) -> None:
    if not is_admin_chat(message):
        return
    active = await SettingsRepository(get_pool()).get_active_date()
    await message.answer(f"Активная дата: {active or 'не выбрана'}")


@router.message(Command("booked"))
async def booked(message: Message) -> None:
    if not is_admin_chat(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 2:
        await message.answer("Формат: /booked 2026-05-06")
        return
    rows = await BookingRepository(get_pool()).list_booked_for_date(date.fromisoformat(parts[1]))
    if not rows:
        await message.answer("Занятых слотов нет.")
        return
    for row in rows:
        times = ", ".join(item.strftime("%H:%M") for item in row["slot_times"])
        await message.answer(
            f"Бронь #{row['id']}\nКлиент: {user_label(row)}\nДата: {row['booking_date']}\nСлоты: {times}\nВремя получения: {row['pickup_time'].strftime('%H:%M')}\nСтатус: {row['status']}",
            reply_markup=admin_booking_keyboard(row["id"]),
        )


@router.message(Command("clear_all_slot"))
async def clear_all_slots(message: Message) -> None:
    if not is_admin_chat(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 2:
        await message.answer("Формат: /clear_all_slot 2026-05-07")
        return
    deleted = await SlotRepository(get_pool()).clear_slots_for_date(date.fromisoformat(parts[1]))
    await message.answer(f"Удалено слотов: {deleted}")


@router.message(Command("clear_bookings"))
async def clear_bookings(message: Message) -> None:
    if not is_admin_chat(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 2:
        await message.answer("Формат: /clear_bookings 2026-05-07")
        return
    count = await BookingRepository(get_pool()).clear_bookings_for_date(date.fromisoformat(parts[1]))
    await message.answer(f"Снято броней: {count}")


@router.message(Command("cleanup_old"))
async def cleanup_old(message: Message) -> None:
    if not is_admin_chat(message):
        return
    deleted = await SlotRepository(get_pool()).cleanup_old(date.today())
    await message.answer(f"Удалено старых свободных слотов: {deleted}")


@router.message(Command("broadcast"))
async def broadcast(message: Message) -> None:
    if not is_admin_chat(message):
        return
    text = (message.text or "").partition(" ")[2].strip()
    if not text:
        await message.answer("Формат: /broadcast Текст сообщения")
        return
    sent = 0
    for telegram_id in await UserRepository(get_pool()).list_all_telegram_ids():
        try:
            await message.bot.send_message(telegram_id, text)
            sent += 1
        except Exception:
            pass
    await message.answer(f"Рассылка отправлена пользователям: {sent}")


@router.message(Command("setwelcome"))
async def set_welcome(message: Message) -> None:
    if not is_admin_chat(message):
        return
    text = (message.text or "").partition(" ")[2].strip()
    if not text:
        await message.answer("Формат: /setwelcome Новый текст приветствия")
        return
    await SettingsRepository(get_pool()).set("welcome_message", text)
    await message.answer("Приветствие обновлено.")


@router.message(Command("reviews"))
async def reviews(message: Message) -> None:
    if not is_admin_chat(message):
        return
    rows = await ReviewRepository(get_pool()).list_recent(20)
    if not rows:
        await message.answer("Отзывов пока нет.")
        return
    lines = [f"#{row['id']} {row['first_name'] or 'Клиент'}: {row['text']}" for row in rows]
    await message.answer("Последние отзывы:\n" + "\n\n".join(lines))


@router.callback_query(F.data.startswith("admin:done:"))
async def done_booking(callback: CallbackQuery) -> None:
    if not is_admin_chat(callback):
        await callback.answer("Нет доступа", show_alert=True)
        return
    booking_id = int(callback.data.rsplit(":", 1)[1])
    booking = await BookingRepository(get_pool()).set_status(booking_id, "completed")
    await callback.message.answer(f"Бронь #{booking_id} отмечена выполненной.")
    if booking:
        async with get_pool().acquire() as conn:
            row = await conn.fetchrow("SELECT telegram_user_id, selected_language FROM users WHERE id = $1", booking["user_id"])
        if row:
            await callback.bot.send_message(
                row["telegram_user_id"],
                "Ваш заказ выполнен. Можете оставить отзыв.",
                reply_markup=review_button(booking_id),
            )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:cancel:"))
async def admin_cancel_booking(callback: CallbackQuery) -> None:
    if not is_admin_chat(callback):
        await callback.answer("Нет доступа", show_alert=True)
        return
    booking_id = int(callback.data.rsplit(":", 1)[1])
    booking = await BookingRepository(get_pool()).set_status(booking_id, "cancelled", "admin")
    await callback.message.answer(f"Бронь #{booking_id} отменена админом.")
    if booking:
        async with get_pool().acquire() as conn:
            row = await conn.fetchrow("SELECT telegram_user_id FROM users WHERE id = $1", booking["user_id"])
        if row:
            await callback.bot.send_message(row["telegram_user_id"], f"Ваша бронь #{booking_id} отменена администратором.")
    await callback.answer()
