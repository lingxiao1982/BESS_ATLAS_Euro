"""几何列工厂 — SQLite 用 JSON(GeoJSON)，PostgreSQL 用 PostGIS Geometry。"""

from __future__ import annotations

from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column

from geoalchemy2 import Geometry

from .config import get_settings


def _is_sqlite() -> bool:
    return get_settings().database_url.startswith("sqlite")


def geospatial_column(
    geometry_type: str = "GEOMETRY",
) -> Mapped[object | None]:
    """返回适合当前 dialect 的几何列定义。"""
    if _is_sqlite():
        return mapped_column(JSON, nullable=True)
    return mapped_column(Geometry(geometry_type, srid=4326), nullable=True)
