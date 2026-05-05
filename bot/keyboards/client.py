from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from bot.i18n.messages import Language, msg


def main_menu(language: Language | str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=msg(language, "book")),
                KeyboardButton(text=msg(language, "my_bookings")),
            ],
            [
                KeyboardButton(text=msg(language, "language")),
                KeyboardButton(text=msg(language, "reviews")),
            ],
        ],
        resize_keyboard=True,
        input_field_placeholder="Prana Pizza Bot",
    )


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Русский", callback_data="lang:ru")],
            [InlineKeyboardButton(text="English", callback_data="lang:en")],
            [InlineKeyboardButton(text="Srpski", callback_data="lang:sr")],
        ]
    )


def slots_keyboard(slots, selected_ids: set[int], language: Language | str) -> InlineKeyboardMarkup:
    slot_buttons: list[InlineKeyboardButton] = []
    for slot in slots:
        slot_id = int(slot["id"])
        text = slot["slot_time"].strftime("%H:%M")
        if slot_id in selected_ids:
            text += " ✅"
        slot_buttons.append(InlineKeyboardButton(text=text, callback_data=f"slot:toggle:{slot_id}"))

    rows = [slot_buttons[index : index + 3] for index in range(0, len(slot_buttons), 3)]
    rows.append([InlineKeyboardButton(text=msg(language, "confirm"), callback_data="slot:confirm")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def user_bookings_keyboard(booking_id: int, language: Language | str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=msg(language, "cancel"), callback_data=f"booking:cancel:{booking_id}")]
        ]
    )


def review_button(booking_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Оставить отзыв", callback_data=f"review:start:{booking_id}")]]
    )
