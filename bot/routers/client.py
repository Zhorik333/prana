from __future__ import annotations

from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.filters import Command

from bot.app_context import get_config, get_pool
from bot.i18n.messages import Language, msg
from bot.keyboards.client import language_keyboard, main_menu, slots_keyboard, user_bookings_keyboard
from bot.repositories.bookings import BookingRepository
from bot.repositories.reviews import ReviewRepository
from bot.repositories.settings import SettingsRepository
from bot.repositories.slots import SlotRepository
from bot.repositories.users import UserRepository
from bot.services.bookings import BookingService
from bot.services.slots import SlotService
from bot.states.reviews import ReviewForm

router = Router()


async def save_user(event) -> tuple[dict, Language]:
    repo = UserRepository(get_pool())
    tg_user = event.from_user
    row = await repo.upsert_from_telegram(tg_user)
    return row, Language(row["selected_language"])


@router.message(Command("start"))
async def start(message: Message) -> None:
    user, language = await save_user(message)
    settings = SettingsRepository(get_pool())
    welcome = await settings.get_welcome(msg(language, "welcome"))
    await message.answer(welcome, reply_markup=main_menu(language))


@router.callback_query(F.data == "client:language")
async def choose_language(callback: CallbackQuery) -> None:
    await save_user(callback)
    await callback.message.answer("Выберите язык / Choose language / Izaberite jezik", reply_markup=language_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("lang:"))
async def set_language(callback: CallbackQuery) -> None:
    language = callback.data.split(":", 1)[1]
    await UserRepository(get_pool()).set_language(callback.from_user.id, language)
    await callback.message.answer(msg(language, "welcome"), reply_markup=main_menu(language))
    await callback.answer()


@router.callback_query(F.data == "client:book")
async def show_slots(callback: CallbackQuery, state: FSMContext) -> None:
    user, language = await save_user(callback)
    pool = get_pool()
    settings = SettingsRepository(pool)
    slots_repo = SlotRepository(pool)
    active_date = await settings.get_active_date()
    dates = await slots_repo.list_dates_with_slots()
    booking_date = SlotService.resolve_client_date(active_date, dates)
    if booking_date is None:
        await callback.message.answer(msg(language, "booking_unavailable"), reply_markup=main_menu(language))
        await callback.answer()
        return
    slots = await slots_repo.list_free_slots(booking_date)
    await state.update_data(selected_slot_ids=[], booking_date=booking_date.isoformat(), free_slots=[dict(row) for row in slots])
    await callback.message.answer("Выберите до 5 слотов подряд:", reply_markup=slots_keyboard(slots, set(), language))
    await callback.answer()


@router.callback_query(F.data.startswith("slot:toggle:"))
async def toggle_slot(callback: CallbackQuery, state: FSMContext) -> None:
    user, language = await save_user(callback)
    slot_id = int(callback.data.rsplit(":", 1)[1])
    data = await state.get_data()
    selected = list(data.get("selected_slot_ids", []))
    if slot_id in selected:
        selected.remove(slot_id)
    else:
        selected.append(slot_id)
    if len(selected) > BookingService.MAX_SLOTS:
        await callback.answer("Максимум 5 слотов", show_alert=True)
        return
    free_slots = data.get("free_slots", [])
    slot_times = [row["slot_time"] for row in free_slots if int(row["id"]) in selected]
    config = get_config()
    try:
        if selected:
            BookingService.validate_selection(slot_times, config.default_step_minutes)
    except ValueError:
        await callback.answer("Можно выбирать только слоты подряд", show_alert=True)
        return
    await state.update_data(selected_slot_ids=selected)
    await callback.message.edit_reply_markup(reply_markup=slots_keyboard(free_slots, set(selected), language))
    await callback.answer()


@router.callback_query(F.data == "slot:confirm")
async def confirm_booking(callback: CallbackQuery, state: FSMContext) -> None:
    user, language = await save_user(callback)
    data = await state.get_data()
    selected = list(data.get("selected_slot_ids", []))
    if not selected:
        await callback.answer("Выберите хотя бы один слот", show_alert=True)
        return
    pool = get_pool()
    repo = BookingRepository(pool)
    config = get_config()
    try:
        booking = await repo.create_booking(callback.from_user.id, selected, config.default_step_minutes)
    except ValueError:
        await callback.message.answer(msg(language, "slot_taken"))
        await callback.answer()
        return
    await state.clear()
    pickup = booking["pickup_time"].strftime("%H:%M")
    await callback.message.answer(msg(language, "booking_confirmed", pickup_time=pickup), reply_markup=main_menu(language))
    admin_chat_id = config.admin_chat_id
    if admin_chat_id:
        await callback.bot.send_message(
            admin_chat_id,
            f"Новая бронь #{booking['id']}\nКлиент: {callback.from_user.first_name} @{callback.from_user.username or '-'}\nTelegram ID: {callback.from_user.id}\nДата: {booking['booking_date']}\nВремя получения: {pickup}",
            reply_markup=__import__("bot.keyboards.admin", fromlist=["admin_booking_keyboard"]).admin_booking_keyboard(booking["id"]),
        )
    await callback.answer()


@router.callback_query(F.data == "client:my_bookings")
async def my_bookings(callback: CallbackQuery) -> None:
    user, language = await save_user(callback)
    rows = await BookingRepository(get_pool()).list_active_for_user(callback.from_user.id)
    if not rows:
        await callback.message.answer("Активных броней нет.", reply_markup=main_menu(language))
        await callback.answer()
        return
    for row in rows:
        times = ", ".join(item.strftime("%H:%M") for item in row["slot_times"])
        await callback.message.answer(
            f"Бронь #{row['id']}\nСлоты: {times}\nВремя получения: {row['pickup_time'].strftime('%H:%M')}",
            reply_markup=user_bookings_keyboard(row["id"], language),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("booking:cancel:"))
async def cancel_booking(callback: CallbackQuery) -> None:
    await save_user(callback)
    booking_id = int(callback.data.rsplit(":", 1)[1])
    booking = await BookingRepository(get_pool()).set_status(booking_id, "cancelled", "user")
    await callback.message.answer("Бронь отменена.")
    config = get_config()
    if config.admin_chat_id:
        await callback.bot.send_message(config.admin_chat_id, f"Клиент отменил бронь #{booking_id}")
    await callback.answer()


@router.callback_query(F.data == "client:reviews")
async def list_reviews(callback: CallbackQuery) -> None:
    user, language = await save_user(callback)
    rows = await ReviewRepository(get_pool()).list_recent(10)
    if not rows:
        await callback.message.answer("Отзывов пока нет.", reply_markup=main_menu(language))
    else:
        lines = [f"{row['first_name'] or 'Клиент'}: {row['text']}" for row in rows]
        await callback.message.answer("Отзывы:\n" + "\n\n".join(lines), reply_markup=main_menu(language))
    await callback.answer()


@router.callback_query(F.data.startswith("review:start:"))
async def start_review(callback: CallbackQuery, state: FSMContext) -> None:
    booking_id = int(callback.data.rsplit(":", 1)[1])
    await state.update_data(review_booking_id=booking_id)
    await state.set_state(ReviewForm.waiting_for_text)
    await callback.message.answer("Напишите ваш отзыв одним сообщением:")
    await callback.answer()


@router.message(ReviewForm.waiting_for_text)
async def save_review(message: Message, state: FSMContext) -> None:
    await save_user(message)
    data = await state.get_data()
    booking_id = int(data["review_booking_id"])
    review = await ReviewRepository(get_pool()).create_review(booking_id, message.from_user.id, message.text or "")
    await state.clear()
    await message.answer("Спасибо за отзыв!")
    config = get_config()
    if config.admin_chat_id:
        await message.bot.send_message(config.admin_chat_id, f"Новый отзыв по брони #{booking_id}:\n{review['text']}")
