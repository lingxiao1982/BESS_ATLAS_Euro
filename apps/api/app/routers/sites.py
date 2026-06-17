"""候选地块 API (API_SPEC §7)。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..common import bad_request, not_found, ok, risk_from_score, score_to_class
from ..database import get_db
from ..models import CandidateSite, Country
from ..geo_utils import to_geojson
from ..schemas import SiteEvaluateRequest
from ..services.scoring import ScoreInputs, compute_scores, explain_scores

router = APIRouter(tags=["sites"])


def _site_summary(s: CandidateSite) -> dict:
    return {
        "site_id": s.site_id,
        "site_name": s.site_name,
        "country_code": s.country_code,
        "latitude": s.latitude,
        "longitude": s.longitude,
        "area_m2": s.area_m2,
        "land_use": s.land_use,
        "estimated_power_mw": s.estimated_power_mw,
        "estimated_capacity_mwh": s.estimated_capacity_mwh,
        "nearest_substation_distance_km": s.nearest_substation_distance_km,
        "possible_voltage_kv": s.possible_voltage_kv,
        "total_score": s.total_score,
        "estimated_project_irr": s.estimated_project_irr,
        "risk_level": s.risk_level,
        "data_source_type": s.data_source_type,
    }


@router.get("/sites")
def list_sites(
    country_code: str | None = Query(None),
    min_score: float | None = Query(None),
    min_irr: float | None = Query(None),
    min_power_mw: float | None = Query(None),
    max_power_mw: float | None = Query(None),
    land_use: str | None = Query(None),
    max_substation_distance_km: float | None = Query(None),
    exclude_environmental_restricted: bool = Query(False),
    bbox: str | None = Query(None, description="minLon,minLat,maxLon,maxLat"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> dict:
    stmt = select(CandidateSite)
    if country_code:
        stmt = stmt.where(CandidateSite.country_code == country_code.upper())
    if min_score is not None:
        stmt = stmt.where(CandidateSite.total_score >= min_score)
    if min_irr is not None:
        stmt = stmt.where(CandidateSite.estimated_project_irr >= min_irr)
    if min_power_mw is not None:
        stmt = stmt.where(CandidateSite.estimated_power_mw >= min_power_mw)
    if max_power_mw is not None:
        stmt = stmt.where(CandidateSite.estimated_power_mw <= max_power_mw)
    if land_use:
        stmt = stmt.where(CandidateSite.land_use == land_use)
    if max_substation_distance_km is not None:
        stmt = stmt.where(
            CandidateSite.nearest_substation_distance_km
            <= max_substation_distance_km
        )
    if bbox:
        west, south, east, north = _parse_bbox(bbox)
        stmt = stmt.where(
            CandidateSite.longitude >= west,
            CandidateSite.longitude <= east,
            CandidateSite.latitude >= south,
            CandidateSite.latitude <= north,
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    stmt = stmt.order_by(CandidateSite.total_score.desc())
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    rows = db.scalars(stmt).all()

    data = [_site_summary(s) for s in rows]
    if exclude_environmental_restricted:
        # red_flags 含环境约束的剔除（在分页后做轻量过滤，演示用途）。
        keep = []
        for s, summ in zip(rows, data):
            if not any("Environmental" in f for f in (s.red_flags or [])):
                keep.append(summ)
        data = keep

    return ok(data, meta={"page": page, "page_size": page_size, "total": total})


@router.get("/sites/{site_id}")
def get_site(site_id: str, db: Session = Depends(get_db)) -> dict:
    s = db.get(CandidateSite, site_id)
    if s is None:
        raise not_found("Site", site_id)
    return ok(
        {
            **_site_summary(s),
            "geometry": to_geojson(s.geom),
            "nearest_substation": s.nearest_substation,
            "scores": s.scores,
            "risk_summary": s.risk_summary,
            "red_flags": s.red_flags,
            "recommended_next_actions": s.recommended_next_actions,
        }
    )


@router.post("/sites/evaluate")
def evaluate_site(
    body: SiteEvaluateRequest, db: Session = Depends(get_db)
) -> dict:
    """对新/现有站址实时评分（不落库）。"""
    country = db.get(Country, body.country_code.upper())
    congestion = "medium"
    if country is None:
        # 允许评估未登记国家，但给出提示性默认。
        congestion = "medium"

    inp = ScoreInputs(
        country_code=body.country_code.upper(),
        area_m2=body.area_m2,
        land_use=body.land_use,
        grid_congestion=congestion,
    )
    scores = compute_scores(inp)
    return ok(
        {
            "scores": scores,
            "score_class": score_to_class(scores["total_score"]),
            "risk_level": risk_from_score(scores["total_score"]),
            "score_explanations": {
                "summary": explain_scores(inp, scores),
            },
            "data_source_type": "estimated",
        }
    )


def _parse_bbox(bbox: str) -> tuple[float, float, float, float]:
    parts = bbox.split(",")
    if len(parts) != 4:
        raise bad_request("bbox must be 'minLon,minLat,maxLon,maxLat'")
    try:
        west, south, east, north = (float(x) for x in parts)
    except ValueError as exc:
        raise bad_request("bbox values must be numeric", {"error": str(exc)})
    return west, south, east, north
