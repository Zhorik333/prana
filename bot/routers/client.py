from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.app_context import get_config, get_pool
from bot.i18n.messages import Language, menu_texts, msg
from bot.keyboards.admin import admin_booking_keyboard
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
MENU_TEXTS = menu_texts()


async def save_user(event) -> tuple[dict, Language]:
    repo = UserRepository(get_pool())
    tg_user = event.from_user
    row = await repo.upsert_from_telegram(tg_user)
    return row, Language(row["selected_language"])


async def safe_delete_message(message: Message | None) -> None:
    if message is None:
        return
    try:
        await message.delete()
    except Exception:
        pass


async def delete_active_screen(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    chat_id = data.get("active_screen_chat_id", message.chat.id)
    for message_id in data.get("active_screen_message_ids", []):
        try:
            await message.bot.delete_message(chat_id=chat_id, message_id=message_id)
        except Exception:
            pass
    await state.update_data(active_screen_message_ids=[], active_screen_chat_id=message.chat.id)


async def remember_active_screen(state: FSMContext, chat_id: int, messages: list[Message]) -> None:
    await state.update_data(
        active_screen_chat_id=chat_id,
        active_screen_message_ids=[message.message_id for message in messages],
    )


async def show_slots_screen(message: Message, state: FSMContext, language: Language) -> None:
    await delete_active_screen(message, state)
    pool = get_pool()
    settings = SettingsRepository(pool)
    slots_repo = SlotRepository(pool)
    active_date = await settings.get_active_date()
    dates = await slots_repo.list_dates_with_slots()
    booking_date = SlotService.resolve_client_date(active_date, dates)
    if booking_date is None:
        sent = await message.answer(msg(language, "booking_unavailable"))
        await remember_active_screen(state, message.chat.id, [sent])
        return

    slots = await slots_repo.list_free_slots(booking_date)
    await state.update_data(
        selected_slot_ids=[],
        booking_date=booking_date.isoformat(),
        free_slots=[dict(row) for row in slots],
    )
    sent = await message.answer(
        "Выберите до 5 слотов подряд:",
        reply_markup=slots_keyboard(slots, set(), language),
    )
    await remember_active_screen(state, message.chat.id, [sent])


async def show_my_bookings_screen(message: Message, state: FSMContext, language: Language, telegram_user_id: int) -> None:
    await delete_active_screen(message, state)
    rows = await BookingRepository(get_pool()).list_active_for_user(telegram_user_id)
    sent_messages: list[Message] = []
    if not rows:
        sent_messages.append(await message.answer("Активных броней нет."))
    else:
        for row in rows:
            times = ", ".join(item.strftime("%H:%M") for item in row["slot_times"])
            sent_messages.append(
                await message.answer(
                    f"Бронь #{row['id']}\n"
                    f"Слоты: {times}\n"
                    f"Время получения: {row['pickup_time'].strftime('%H:%M')}",
                    reply_markup=user_bookings_keyboard(row["id"], language),
                )
            )
    await remember_active_screen(state, message.chat.id, sent_messages)


async def show_language_screen(message: Message, state: FSMContext) -> None:
    await delete_active_screen(message, state)
    sent = await message.answer(
        "Выберите язык / Choose language / Izaberite jezik",
        reply_markup=language_keyboard(),
    )
    await remember_active_screen(state, message.chat.id, [sent])


async def show_reviews_screen(message: Message, state: FSMContext, language: Language) -> None:
    await delete_active_screen(message, state)
    rows = await ReviewRepository(get_pool()).list_recent(10)
    if not rows:
        text = "Отзывов пока нет."
    else:
        lines = [f"{row['first_name'] or 'Клиент'}: {row['text']}" for row in rows]
        text = "Отзывы:\n" + "\n\n".join(lines)
    sent = await message.answer(text)
    await remember_active_screen(state, message.chat.id, [sent])


@router.message(Command("start"))
async def start(message: Message, state: FSMContext) -> None:
    user, language = await save_user(message)
    await delete_active_screen(message, state)
    settings = SettingsRepository(get_pool())
    welcome = await settings.get_welcome(msg(language, "welcome"))
    sent = await message.answer(welcome, reply_markup=main_menu(language))
    await remember_active_screen(state, message.chat.id, [sent])


@router.message(F.text.in_(MENU_TEXTS["book"]))
async def book_from_reply_menu(message: Message, state: FSMContext) -> None:
    user, language = await save_user(message)
    await safe_delete_message(message)
    await show_slots_screen(message, state, language)


@router.message(F.text.in_(MENU_TEXTS["my_bookings"]))
async def my_bookings_from_reply_menu(message: Message, state: FSMContext) -> None:
    user, language = await save_user(message)
    await safe_delete_message(message)
    await show_my_bookings_screen(message, state, language, message.from_user.id)


@router.message(F.text.in_(MENU_TEXTS["language"]))
async def language_from_reply_menu(message: Message, state: FSMContext) -> None:
    await save_user(message)
    await safe_delete_message(message)
    await show_language_screen(message, state)


@router.message(F.text.in_(MENU_TEXTS["reviews"]))
async def reviews_from_reply_menu(message: Message, state: FSMContext) -> None:
    user, language = await save_user(message)
    await safe_delete_message(message)
    await show_reviews_screen(message, state, language)


@router.callback_query(F.data == "client:language")
async def choose_language(callback: CallbackQuery, state: FSMContext) -> None:
    await save_user(callback)
    await show_language_screen(callback.message, state)
    await callback.answer()


@router.callback_query(F.data.startswith("lang:"))
async def set_language(callback: CallbackQuery, state: FSMContext) -> None:
    language = callback.data.split(":", 1)[1]
    await UserRepository(get_pool()).set_language(callback.from_user.id, language)
    await delete_active_screen(callback.message, state)
    sent = await callback.message.answer(msg(language, "welcome"), reply_markup=main_menu(language))
    await remember_active_screen(state, callback.message.chat.id, [sent])
    await callback.answer()


@router.callback_query(F.data == "client:book")
async def show_slots(callback: CallbackQuery, state: FSMContext) -> None:
    user, language = await save_user(callback)
    await show_slots_screen(callback.message, state, language)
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

    await delete_active_screen(callback.message, state)
    pickup = booking["pickup_time"].strftime("%H:%M")
    sent = await callback.message.answer(msg(language, "booking_confirmed", pickup_time=pickup))
    await remember_active_screen(state, callback.message.chat.id, [sent])
    admin_chat_id = config.admin_chat_id
    if admin_chat_id:
        await callback.bot.send_message(
            admin_chat_id,
            f"Новая бронь #{booking['id']}\n"
            f"Клиент: {callback.from_user.first_name} @{callback.from_user.username or '-'}\n"
            f"Telegram ID: {callback.from_user.id}\n"
            f"Дата: {booking['booking_date']}\n"
            f"Время получения: {pickup}",
            reply_markup=admin_booking_keyboard(booking["id"]),
        )
    await callback.answer()


@router.callback_query(F.data == "client:my_bookings")
async def my_bookings(callback: CallbackQuery, state: FSMContext) -> None:
    user, language = await save_user(callback)
    await show_my_bookings_screen(callback.message, state, language, callback.from_user.id)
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
async def list_reviews(callback: CallbackQuery, state: FSMContext) -> None:
    user, language = await save_user(callback)
    await show_reviews_screen(callback.message, state, language)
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
