"""电网资产 API (API_SPEC §8)。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..common import bad_request, ok
from ..database import get_db
from ..geo_utils import to_geojson
from ..models import GridAsset

router = APIRouter(tags=["grid-assets"])


@router.get("/grid-assets")
def list_grid_assets(
    country_code: str | None = Query(None),
    asset_type: str | None = Query(None),
    min_voltage_kv: float | None = Query(None),
    bbox: str | None = Query(None, description="minLon,minLat,maxLon,maxLat"),
    db: Session = Depends(get_db),
) -> dict:
    stmt = select(GridAsset)
    if country_code:
        stmt = stmt.where(GridAsset.country_code == country_code.upper())
    if asset_type:
        stmt = stmt.where(GridAsset.asset_type == asset_type)
    if min_voltage_kv is not None:
        stmt = stmt.where(GridAsset.voltage_kv >= min_voltage_kv)
    if bbox:
        parts = bbox.split(",")
        if len(parts) != 4:
            raise bad_request("bbox must be 'minLon,minLat,maxLon,maxLat'")
        west, south, east, north = (float(x) for x in parts)
        stmt = stmt.where(
            GridAsset.longitude >= west,
            GridAsset.longitude <= east,
            GridAsset.latitude >= south,
            GridAsset.latitude <= north,
        )

    rows = db.scalars(stmt).all()
    data = [
        {
            "asset_id": a.asset_id,
            "asset_type": a.asset_type,
            "name": a.name,
            "country_code": a.country_code,
            "voltage_kv": a.voltage_kv,
            "operator": a.operator,
            "geometry": to_geojson(a.geom),
            "source": a.source,
            "data_source_type": a.data_source_type,
            "data_quality": a.data_quality,
        }
        for a in rows
    ]
    return ok(data)
