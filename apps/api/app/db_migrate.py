"""Alembic migration runner — schema source is ORM models + database/migrations."""

from __future__ import annotations

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config

from .config import get_settings

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[3]


def run_migrations() -> None:
    """Apply ``alembic upgrade head`` for the current ``DATABASE_URL``."""
    settings = get_settings()
    cfg = Config()
    cfg.set_main_option("script_location", str(_REPO_ROOT / "database" / "migrations"))
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(cfg, "head")
    logger.info("Database migrations applied (head)")
