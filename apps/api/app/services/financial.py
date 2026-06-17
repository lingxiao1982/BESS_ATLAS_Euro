"""BESS 财务测算服务 — Python port，与 ``packages/revenue-engine`` 契约一致。

实现 API_SPEC §10：NPV / IRR / payback / DSCR / 2h-4h 对比。
"""

from __future__ import annotations

from dataclasses import dataclass, field

#: 各国 2h merchant 收入基准 (EUR/MW/年)；API 层在未传 merchant 时使用。
MERCHANT_BASELINE_2H: dict[str, float] = {
    "DE": 85000.0,
    "NL": 88000.0,
    "BE": 82000.0,
    "AT": 78000.0,
}
_DURATION_REVENUE_FACTOR = {2.0: 1.0, 4.0: 1.5}

DISCLAIMER = "Preliminary screening estimate only. Not investment advice."


def _round(v: float, decimals: int = 2) -> float:
    factor = 10**decimals
    return round(v * factor + 1e-12) / factor


def npv(rate: float, cashflows: list[float]) -> float:
    """NPV：cashflows[0] 为第 0 年。"""
    return float(sum(cf / (1.0 + rate) ** t for t, cf in enumerate(cashflows)))


def irr(cashflows: list[float]) -> float | None:
    """二分法 IRR（TS ``irr`` port）。"""
    if not (min(cashflows) < 0 < max(cashflows)):
        return None
    low, high = -0.9, 2.0
    for _ in range(160):
        mid = (low + high) / 2.0
        value = npv(mid, cashflows)
        if abs(value) < 1e-7:
            return _round(mid, 4)
        if npv(low, cashflows) * value <= 0:
            high = mid
        else:
            low = mid
    return _round((low + high) / 2.0, 4)


@dataclass
class RevenueInput:
    """对应 API_SPEC §10.1 / TS ``RevenueInput``。"""

    country_code: str
    power_mw: float
    capacity_mwh: float
    capex_eur_mwh: float = 350000.0
    grid_connection_cost_eur: float = 0.0
    opex_eur_mw_year: float = 25000.0
    round_trip_efficiency: float = 0.86
    annual_degradation: float = 0.025
    operating_years: int = 15
    debt_ratio: float = 0.70
    interest_rate: float = 0.055
    loan_tenor_years: int = 12
    merchant_revenue_eur_mw_year: float | None = None
    tolling_revenue_eur_mw_year: float = 0.0
    discount_rate: float = 0.08


def validate_revenue_input(inp: RevenueInput) -> None:
    """输入校验（TS ``validateRevenueInput`` port）。"""
    if inp.power_mw <= 0:
        raise ValueError("Power must be greater than zero.")
    if inp.capacity_mwh <= 0:
        raise ValueError("Capacity must be greater than zero.")
    if inp.capex_eur_mwh <= 0:
        raise ValueError("CAPEX must be greater than zero.")
    if inp.opex_eur_mw_year < 0:
        raise ValueError("OPEX cannot be negative.")
    rte = inp.round_trip_efficiency
    if rte <= 0 or rte > 1:
        raise ValueError("RTE must be between 0 and 100%.")
    if inp.debt_ratio < 0 or inp.debt_ratio > 1:
        raise ValueError("Debt ratio must be between 0 and 100%.")


def _baseline_merchant(country_code: str, capacity_mwh: float, power_mw: float) -> float:
    """API 层默认 merchant（非 TS 引擎核心，仅缺省填充）。"""
    base = MERCHANT_BASELINE_2H.get(country_code, 80000.0)
    duration = (capacity_mwh / power_mw) if power_mw else 2.0
    factor = _DURATION_REVENUE_FACTOR.get(
        round(duration, 1), max(1.0, min(1.5, duration / 2.0))
    )
    return base * factor


def calculate(inp: RevenueInput) -> dict:
    """完整财务测算（TS ``calculateRevenue`` port + API merchant 缺省）。"""
    validate_revenue_input(inp)
    merchant = (
        inp.merchant_revenue_eur_mw_year
        if inp.merchant_revenue_eur_mw_year is not None
        else _baseline_merchant(inp.country_code, inp.capacity_mwh, inp.power_mw)
    )
    years = inp.operating_years
    degradation = inp.annual_degradation
    discount = inp.discount_rate
    debt_ratio = inp.debt_ratio
    interest = inp.interest_rate
    tenor = inp.loan_tenor_years

    total_capex = inp.capacity_mwh * inp.capex_eur_mwh + inp.grid_connection_cost_eur
    annual_revenue = inp.power_mw * (merchant + inp.tolling_revenue_eur_mw_year)
    annual_opex = inp.power_mw * inp.opex_eur_mw_year
    year_one_ebitda = annual_revenue - annual_opex

    project_cashflows = [-total_capex]
    for year in range(1, years + 1):
        revenue = annual_revenue * (1.0 - degradation) ** (year - 1)
        project_cashflows.append(revenue - annual_opex)

    project_irr = irr(project_cashflows)
    project_npv = npv(discount, project_cashflows)

    debt_principal = total_capex * debt_ratio
    annual_debt_service = (
        (debt_principal * interest) / (1.0 - (1.0 + interest) ** -tenor)
        if tenor > 0
        else 0.0
    )
    equity_cashflows = [-total_capex * (1.0 - debt_ratio)]
    for year in range(1, years + 1):
        debt_service = annual_debt_service if year <= tenor else 0.0
        equity_cashflows.append(project_cashflows[year] - debt_service)

    cumulative = -total_capex
    payback: float | None = None
    for year in range(1, len(project_cashflows)):
        previous = cumulative
        cumulative += project_cashflows[year]
        if payback is None and cumulative >= 0:
            payback = _round(year - 1 + (-previous / project_cashflows[year]), 2)

    return {
        "power_mw": inp.power_mw,
        "capacity_mwh": inp.capacity_mwh,
        "total_capex_eur": _round(total_capex, 0),
        "annual_revenue_eur": _round(annual_revenue, 0),
        "annual_opex_eur": _round(annual_opex, 0),
        "ebitda_eur": _round(year_one_ebitda, 0),
        "npv_eur": _round(project_npv, 0),
        "project_irr": project_irr,
        "equity_irr": irr(equity_cashflows),
        "payback_years": payback,
        "simplified_dscr": (
            _round(year_one_ebitda / annual_debt_service, 2)
            if annual_debt_service > 0
            else None
        ),
        "disclaimer": DISCLAIMER,
    }


@dataclass
class CompareInput:
    """对应 API_SPEC §10.2 / TS compareDuration 输入。"""

    country_code: str
    power_mw: float
    durations_h: list[float] = field(default_factory=lambda: [2.0, 4.0])
    capex_eur_mwh: float = 350000.0
    opex_eur_mw_year: float = 25000.0
    discount_rate: float = 0.08
    merchant_revenue_eur_mw_year: float | None = None
    grid_connection_cost_eur: float = 0.0


def compare_durations(inp: CompareInput) -> list[dict]:
    """2h/4h 对比（TS ``compareDuration`` port）。"""
    results: list[dict] = []
    for duration in inp.durations_h:
        capacity = inp.power_mw * duration
        rev = calculate(
            RevenueInput(
                country_code=inp.country_code,
                power_mw=inp.power_mw,
                capacity_mwh=capacity,
                capex_eur_mwh=inp.capex_eur_mwh,
                opex_eur_mw_year=inp.opex_eur_mw_year,
                discount_rate=inp.discount_rate,
                merchant_revenue_eur_mw_year=inp.merchant_revenue_eur_mw_year,
                grid_connection_cost_eur=inp.grid_connection_cost_eur,
            )
        )
        results.append(
            {
                "duration_h": duration,
                "capacity_mwh": rev["capacity_mwh"],
                "annual_revenue_eur": rev["annual_revenue_eur"],
                "project_irr": rev["project_irr"],
            }
        )
    return results
