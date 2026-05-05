from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def admin_booking_keyboard(booking_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Заказ выполнен", callback_data=f"admin:done:{booking_id}")],
            [InlineKeyboardButton(text="Отменить бронь", callback_data=f"admin:cancel:{booking_id}")],
        ]
    )
