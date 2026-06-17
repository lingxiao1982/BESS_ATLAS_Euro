"""GeoJSON ↔ PostGIS 几何转换工具。"""

from __future__ import annotations

from typing import Any

from geoalchemy2.elements import WKTElement
from geoalchemy2.shape import to_shape
from shapely.geometry import mapping

from .config import get_settings


def _is_sqlite() -> bool:
    return get_settings().database_url.startswith("sqlite")


def point_geojson(lng: float, lat: float) -> dict[str, Any]:
    """构造 GeoJSON Point。"""
    return {"type": "Point", "coordinates": [lng, lat]}


def point_wkt(lng: float, lat: float) -> WKTElement:
    """由 WGS84 经纬度构造 SRID=4326 的 Point WKT（PostGIS）。"""
    return WKTElement(f"POINT({lng} {lat})", srid=4326)


def make_point(lng: float, lat: float) -> dict[str, Any] | WKTElement:
    """按 dialect 构造 Point（SQLite→GeoJSON dict，Postgres→WKTElement）。"""
    if _is_sqlite():
        return point_geojson(lng, lat)
    return point_wkt(lng, lat)


def to_geojson(geom: Any) -> dict[str, Any] | None:
    """将 ORM 几何列转为 GeoJSON dict。"""
    if geom is None:
        return None
    if isinstance(geom, dict):
        return geom
    return mapping(to_shape(geom))


def point_coords(geom: Any) -> tuple[float | None, float | None]:
    """从 Point 几何提取 (lat, lng)。"""
    if geom is None:
        return None, None
    if isinstance(geom, dict) and geom.get("type") == "Point":
        lng, lat = geom["coordinates"]
        return float(lat), float(lng)
    shape = to_shape(geom)
    return float(shape.y), float(shape.x)
