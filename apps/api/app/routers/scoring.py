"""评分 API (API_SPEC §9)。"""

from __future__ import annotations

from fastapi import APIRouter

from ..common import ok
from ..schemas import ScoringSiteRequest
from ..services.scoring import ScoreInputs, bess_suitability_score

router = APIRouter(tags=["scoring"])


@router.post("/scoring/site")
def score_site(body: ScoringSiteRequest) -> dict:
    inp = ScoreInputs(
        country_code=body.inputs.country_code.upper(),
        average_daily_spread_eur_mwh=body.inputs.average_daily_spread_eur_mwh,
        negative_price_hours=body.inputs.negative_price_hours,
        high_price_hours=body.inputs.high_price_hours,
        volatility_index=body.inputs.volatility_index,
        nearest_substation_distance_km=body.inputs.nearest_substation_distance_km,
        possible_voltage_kv=body.inputs.possible_voltage_kv,
        area_m2=body.inputs.area_m2,
        land_use=body.inputs.land_use,
        environmental_restriction=body.inputs.environmental_restriction,
        community_sentiment_index=body.inputs.community_sentiment_index,
        permitting_months=body.inputs.permitting_months,
        grid_available_capacity_mw=body.inputs.grid_available_capacity_mw,
        grid_congestion=body.inputs.grid_congestion,
    )
    result = bess_suitability_score(inp)
    return ok(
        {
            "site_id": body.site_id,
            "scores": result["scores"],
            "weights": result["weights"],
            "explanations": result["explanations"],
            "data_quality": result["data_quality"],
        }
    )
