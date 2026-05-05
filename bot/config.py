from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import time

from dotenv import load_dotenv


def parse_time(value: str) -> time:
    hours, minutes = value.split(":", 1)
    return time(int(hours), int(minutes))


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_chat_id: int
    database_url: str
    default_start_time: time
    default_end_time: time
    default_step_minutes: int


def load_config() -> Config:
    load_dotenv()
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    database_url = os.getenv("DATABASE_URL", "").strip()
    admin_chat_id_raw = os.getenv("ADMIN_CHAT_ID", "0").strip()
    if not bot_token:
        raise RuntimeError("BOT_TOKEN is not set")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set")
    return Config(
        bot_token=bot_token,
        admin_chat_id=int(admin_chat_id_raw),
        database_url=database_url,
        default_start_time=parse_time(os.getenv("DEFAULT_START_TIME", "14:00")),
        default_end_time=parse_time(os.getenv("DEFAULT_END_TIME", "19:00")),
        default_step_minutes=int(os.getenv("DEFAULT_STEP_MINUTES", "10")),
    )
