"""收益/财务测算 API (API_SPEC §10)。"""

from __future__ import annotations

from fastapi import APIRouter

from ..common import ok
from ..schemas import RevenueCalculateRequest, RevenueCompareRequest
from ..services.financial import (
    CompareInput,
    RevenueInput,
    calculate,
    compare_durations,
)

router = APIRouter(tags=["revenue"])


@router.post("/revenue/calculate")
def revenue_calculate(body: RevenueCalculateRequest) -> dict:
    result = calculate(
        RevenueInput(
            country_code=body.country_code.upper(),
            power_mw=body.power_mw,
            capacity_mwh=body.capacity_mwh,
            capex_eur_mwh=body.capex_eur_mwh,
            grid_connection_cost_eur=body.grid_connection_cost_eur,
            opex_eur_mw_year=body.opex_eur_mw_year,
            round_trip_efficiency=body.round_trip_efficiency,
            annual_degradation=body.annual_degradation,
            operating_years=body.operating_years,
            debt_ratio=body.debt_ratio,
            interest_rate=body.interest_rate,
            loan_tenor_years=body.loan_tenor_years,
            merchant_revenue_eur_mw_year=body.merchant_revenue_eur_mw_year,
            tolling_revenue_eur_mw_year=body.tolling_revenue_eur_mw_year,
            discount_rate=body.discount_rate,
        )
    )
    return ok(result)


@router.post("/revenue/compare-duration")
def revenue_compare(body: RevenueCompareRequest) -> dict:
    results = compare_durations(
        CompareInput(
            country_code=body.country_code.upper(),
            power_mw=body.power_mw,
            durations_h=body.durations_h,
            capex_eur_mwh=body.capex_eur_mwh,
            opex_eur_mw_year=body.opex_eur_mw_year,
            discount_rate=body.discount_rate,
        )
    )
    return ok(results)
