from __future__ import annotations

from bot.config import Config

_db_pool = None
_config: Config | None = None


def setup(db_pool, config: Config) -> None:
    global _db_pool, _config
    _db_pool = db_pool
    _config = config


def get_pool():
    if _db_pool is None:
        raise RuntimeError("Application pool is not configured")
    return _db_pool


def get_config() -> Config:
    if _config is None:
        raise RuntimeError("Application config is not configured")
    return _config
