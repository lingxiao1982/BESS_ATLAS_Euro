"""健康检查 (API_SPEC §3)。"""

from __future__ import annotations

from fastapi import APIRouter

from ..common import ok
from ..config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    return ok(
        {
            "status": "ok",
            "service": settings.app_name,
            "version": settings.version,
        }
    )
