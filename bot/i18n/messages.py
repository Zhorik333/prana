from __future__ import annotations

from enum import StrEnum


class Language(StrEnum):
    RU = "ru"
    EN = "en"
    SR = "sr"


MESSAGES: dict[Language, dict[str, str]] = {
    Language.RU: {
        "welcome": "Добро пожаловать! Здесь вы можете забронировать время получения пиццы",
        "book": "Забронировать",
        "my_bookings": "Мои брони",
        "language": "ru/en/sr",
        "reviews": "Отзывы",
        "confirm": "Подтвердить",
        "cancel": "Отменить",
        "booking_confirmed": "Бронь подтверждена. Время получения: {pickup_time}",
        "booking_unavailable": "Сейчас бронирование временно недоступно.",
        "slot_taken": "Этот слот уже занят, выберите другое время.",
    },
    Language.EN: {
        "welcome": "Welcome! Here you can book your pizza pickup time",
        "book": "Book",
        "my_bookings": "My bookings",
        "language": "ru/en/sr",
        "reviews": "Reviews",
        "confirm": "Confirm",
        "cancel": "Cancel",
        "booking_confirmed": "Booking confirmed. Pickup time: {pickup_time}",
        "booking_unavailable": "Booking is temporarily unavailable.",
        "slot_taken": "This slot is already taken, please choose another time.",
    },
    Language.SR: {
        "welcome": "Dobro došli! Ovde možete rezervisati vreme preuzimanja pizze",
        "book": "Rezerviši",
        "my_bookings": "Moje rezervacije",
        "language": "ru/en/sr",
        "reviews": "Recenzije",
        "confirm": "Potvrdi",
        "cancel": "Otkaži",
        "booking_confirmed": "Rezervacija je potvrđena. Vreme preuzimanja: {pickup_time}",
        "booking_unavailable": "Rezervacija trenutno nije dostupna.",
        "slot_taken": "Ovaj termin je već zauzet, izaberite drugo vreme.",
    },
}


def detect_language(telegram_language_code: str | None) -> Language:
    if not telegram_language_code:
        return Language.RU
    code = telegram_language_code.lower().split("-", 1)[0]
    if code == "en":
        return Language.EN
    if code == "sr":
        return Language.SR
    return Language.RU


def menu_texts() -> dict[str, set[str]]:
    return {
        "book": {messages["book"] for messages in MESSAGES.values()},
        "my_bookings": {messages["my_bookings"] for messages in MESSAGES.values()},
        "language": {messages["language"] for messages in MESSAGES.values()},
        "reviews": {messages["reviews"] for messages in MESSAGES.values()},
    }


def msg(language: Language | str | None, key: str, **kwargs: object) -> str:
    try:
        lang = Language(language or Language.RU)
    except ValueError:
        lang = Language.RU
    template = MESSAGES.get(lang, MESSAGES[Language.RU]).get(key, MESSAGES[Language.RU].get(key, key))
    return template.format(**kwargs)
