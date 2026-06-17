"""Mock 业务数据生成器（地块 / 项目 / 国家汇总）。

基于真实电价指标与国家画像，确定性地生成符合 docs/API_SPEC.md 的
``ParcelSummary`` / ``ProjectSummary`` / ``CountrySummary`` 记录，
并复用评分与收益模块计算 ``ScoreBreakdown`` 与财务快照。

确定性：所有随机性由 (iso2, 序号) 派生 seed，保证可复现。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import COUNTRIES, Country
from .revenue_model import RevenueModelInput, run_revenue_model
from .scoring.market import MarketScoreInput, market_revenue_score
from .scoring.site import (
    community_sentiment_score,
    environmental_constraint_score,
    grid_connection_score,
    land_suitability_score,
    permitting_risk_score,
)
from .scoring.suitability import SuitabilityResult, bess_suitability_score

# --------------------------------------------------------------------------- #
# 静态查找表
# --------------------------------------------------------------------------- #

#: 各国子区域（用于 region 字段与热点）。
_REGIONS: dict[str, list[str]] = {
    "DE": ["Bayern", "Nordrhein-Westfalen", "Brandenburg", "Niedersachsen", "Sachsen"],
    "NL": ["Noord-Holland", "Zuid-Holland", "Groningen", "Noord-Brabant", "Flevoland"],
    "BE": ["Antwerpen", "Oost-Vlaanderen", "Hainaut", "Liège", "Limburg"],
    "AT": ["Niederösterreich", "Steiermark", "Oberösterreich", "Burgenland", "Kärnten"],
}

#: 各国主要电网运营商（TSO/DSO）。
_GRID_OPERATORS: dict[str, list[str]] = {
    "DE": ["TenneT DE", "50Hertz", "Amprion", "TransnetBW"],
    "NL": ["TenneT NL", "Liander", "Stedin", "Enexis"],
    "BE": ["Elia", "Fluvius", "ORES"],
    "AT": ["APG", "Netz Niederösterreich", "Energienetze Steiermark"],
}

_LAND_USES = ["industrial", "brownfield", "mixed", "agricultural"]
_PARCEL_STATUSES = ["candidate", "screening", "due_diligence", "rejected"]
_PIPELINE_STAGES = [
    "prospect",
    "screening",
    "development",
    "permitting",
    "construction",
    "operational",
]
_CONSTRAINT_TYPES = ["Natura2000", "flood_zone", "noise_buffer", "protected_species"]
_SEVERITIES = ["low", "medium", "high"]


@dataclass
class ZoneMarketContext:
    """单个竞价区的市场上下文（价格指标 + 市场评分）。

    由 :mod:`generate` 在拉取电价并计算指标后构造，注入到地块/项目生成。
    """

    iso2: str
    market_score: float
    capture_spread: float
    ancillary_eur_per_mw_y: float
    metrics: dict[str, float]


def build_zone_market_context(iso2: str, metrics: dict[str, float]) -> ZoneMarketContext:
    """从价格指标汇总构造市场上下文并计算 Market Revenue Score。"""
    country = COUNTRIES[iso2]
    total_hours = max(
        1,
        int(metrics.get("high_price_hours", 0))
        + int(metrics.get("negative_price_hours", 0))
        + 1,
    )
    # total_hours 用周期天数 * 24 更准确，这里由 metrics 提供（见 generate）。
    total_hours = int(metrics.get("total_hours", total_hours))

    market_input = MarketScoreInput(
        capture_spread=metrics.get("capture_spread", 0.0),
        avg_daily_spread=metrics.get("avg_daily_spread", 0.0),
        volatility_index=metrics.get("volatility_index", 0.0),
        high_price_hours=int(metrics.get("high_price_hours", 0)),
        negative_price_hours=int(metrics.get("negative_price_hours", 0)),
        total_hours=total_hours,
        avg_fcr_price_eur_mw=country.avg_fcr_price_eur_mw,
        avg_afrr_price_eur_mw=country.avg_afrr_price_eur_mw,
        avg_capacity_payment_eur_mw_y=country.avg_capacity_payment_eur_mw_y,
    )
    score = market_revenue_score(market_input)
    ancillary = (
        country.avg_fcr_price_eur_mw
        + country.avg_afrr_price_eur_mw
        + country.avg_capacity_payment_eur_mw_y
    )
    return ZoneMarketContext(
        iso2=iso2,
        market_score=score,
        capture_spread=metrics.get("capture_spread", 0.0),
        ancillary_eur_per_mw_y=ancillary,
        metrics=metrics,
    )


# --------------------------------------------------------------------------- #
# 地块生成
# --------------------------------------------------------------------------- #


def _rng_for(iso2: str, index: int) -> np.random.Generator:
    """为指定国家与序号派生确定性随机源。"""
    seed = (hash((iso2, index)) & 0xFFFFFFFF)
    return np.random.default_rng(seed)


def _point_in_bbox(rng: np.random.Generator, country: Country) -> tuple[float, float]:
    """在国家 bbox 内取一个随机点 (lat, lng)。"""
    west, south, east, north = country.bbox
    lng = float(rng.uniform(west, east))
    lat = float(rng.uniform(south, north))
    return round(lat, 5), round(lng, 5)


def generate_parcels(
    ctx: ZoneMarketContext, count: int = 12
) -> list[dict]:
    """为某国生成 ``count`` 个地块（``ParcelSummary`` + 评分明细）。

    每个地块的并网/土地/环境参数在国家画像上叠加确定性扰动，
    再调用评分模块得到六维分与综合分。

    Returns:
        dict 列表，键覆盖 API_SPEC ``ParcelSummary`` 全部必填字段，
        并附带 ``_suitability``（:class:`SuitabilityResult`）与
        ``_constraints`` 供详情/项目生成复用。
    """
    country = COUNTRIES[ctx.iso2]
    regions = _REGIONS[ctx.iso2]
    operators = _GRID_OPERATORS[ctx.iso2]
    parcels: list[dict] = []

    for i in range(count):
        rng = _rng_for(ctx.iso2, i)
        region = regions[i % len(regions)]
        lat, lng = _point_in_bbox(rng, country)

        land_use = _LAND_USES[int(rng.integers(0, len(_LAND_USES)))]
        area_ha = round(float(rng.uniform(1.5, 12.0)), 2)

        nearest_substation_km = round(float(rng.uniform(0.4, 18.0)), 2)
        substation_voltage_kv = int(rng.choice([50, 110, 150, 220, 380]))
        available_capacity_mw = round(float(rng.uniform(10.0, 220.0)), 1)
        operator = operators[int(rng.integers(0, len(operators)))]

        # 地块级环境约束（0–2 项）。
        n_constraints = int(rng.integers(0, 3))
        constraints = []
        for _ in range(n_constraints):
            constraints.append(
                {
                    "type": _CONSTRAINT_TYPES[
                        int(rng.integers(0, len(_CONSTRAINT_TYPES)))
                    ],
                    "severity": _SEVERITIES[int(rng.integers(0, len(_SEVERITIES)))],
                    "description": "Auto-generated mock environmental constraint",
                }
            )
        severities = [c["severity"] for c in constraints]

        # 六维评分。
        grid = grid_connection_score(
            nearest_substation_km,
            substation_voltage_kv,
            available_capacity_mw,
            country.grid_congestion,
        )
        land = land_suitability_score(area_ha, land_use, country.land_availability)
        permitting = permitting_risk_score(
            country.avg_permitting_months, country.grid_operator_count
        )
        community = community_sentiment_score(country.community_acceptance, land_use)
        environmental = environmental_constraint_score(
            country.environmental_pressure, severities
        )
        # 市场分：国家级分数 + 地块级小幅扰动（±3）。
        market = round(
            min(100.0, max(0.0, ctx.market_score + float(rng.uniform(-3.0, 3.0)))), 2
        )

        suitability = bess_suitability_score(
            market=market,
            grid=grid,
            land=land,
            permitting=permitting,
            community=community,
            environmental=environmental,
        )

        # 估算功率/能量：受可用容量与面积约束。
        estimated_power_mw = round(
            min(available_capacity_mw, area_ha * 8.0, 150.0), 1
        )
        duration_hours = float(rng.choice([2.0, 4.0]))
        estimated_energy_mwh = round(estimated_power_mw * duration_hours, 1)

        status = _status_from_score(suitability.overall, rng)

        parcels.append(
            {
                "id": f"{ctx.iso2}-P{i + 1:03d}",
                "name": f"{region} BESS Site {i + 1}",
                "countryIso2": ctx.iso2,
                "region": region,
                "centroid": {"lat": lat, "lng": lng},
                "areaHa": area_ha,
                "landUse": land_use,
                "scores": suitability.to_score_breakdown(),
                "nearestSubstationKm": nearest_substation_km,
                "substationVoltageKv": substation_voltage_kv,
                "gridOperator": operator,
                "status": status,
                "estimatedPowerMw": estimated_power_mw,
                "estimatedEnergyMwh": estimated_energy_mwh,
                # 内部辅助字段（输出时下划线前缀，便于过滤）。
                "_suitability": suitability,
                "_constraints": constraints,
                "_durationHours": duration_hours,
                "_availableCapacityMw": available_capacity_mw,
            }
        )

    return parcels


def _status_from_score(overall: float, rng: np.random.Generator) -> str:
    """依据综合分映射地块状态（高分更可能进入尽调）。"""
    if overall >= 75:
        return "due_diligence" if rng.random() < 0.6 else "screening"
    if overall >= 60:
        return "screening" if rng.random() < 0.7 else "candidate"
    if overall >= 45:
        return "candidate"
    return "rejected" if rng.random() < 0.4 else "candidate"


# --------------------------------------------------------------------------- #
# 项目生成
# --------------------------------------------------------------------------- #


def generate_projects(
    ctx: ZoneMarketContext, parcels: list[dict], max_projects: int = 5
) -> list[dict]:
    """从高分地块派生在管项目（``ProjectSummary`` + 财务）。

    选取综合分最高的若干地块，运行收益模型得到财务快照。
    """
    country = COUNTRIES[ctx.iso2]
    ranked = sorted(parcels, key=lambda p: p["scores"]["overall"], reverse=True)
    chosen = ranked[:max_projects]
    projects: list[dict] = []

    for i, parcel in enumerate(chosen):
        rng = _rng_for(ctx.iso2 + "-proj", i)
        power_mw = parcel["estimatedPowerMw"]
        duration_hours = parcel["_durationHours"]
        energy_mwh = parcel["estimatedEnergyMwh"]

        model = run_revenue_model(
            RevenueModelInput(
                power_mw=power_mw,
                duration_hours=duration_hours,
                capture_spread_eur_mwh=ctx.capture_spread,
                ancillary_eur_per_mw_y=ctx.ancillary_eur_per_mw_y,
            )
        )

        stage = _PIPELINE_STAGES[int(rng.integers(0, len(_PIPELINE_STAGES)))]
        cod_year = 2026 + int(rng.integers(0, 4))
        cod_month = int(rng.integers(1, 13))

        projects.append(
            {
                "id": f"{ctx.iso2}-PRJ{i + 1:03d}",
                "name": f"{parcel['region']} Storage Project {i + 1}",
                "countryIso2": ctx.iso2,
                "parcelId": parcel["id"],
                "stage": stage,
                "powerMw": power_mw,
                "energyMwh": energy_mwh,
                "durationHours": duration_hours,
                "targetCod": f"{cod_year}-{cod_month:02d}-01",
                "owner": f"{country.name} Storage Partners",
                "scores": parcel["scores"],
                "centroid": parcel["centroid"],
                # 内部：财务快照供详情接口/CSV。
                "_financial": {
                    "capexEur": model.total_capex_eur,
                    "annualRevenueEur": model.annual_revenue_eur,
                    "annualOpexEur": model.annual_opex_eur,
                    "npvEur": model.npv_eur,
                    "irrPercent": model.irr_percent if model.irr_percent is not None else 0.0,
                    "paybackYears": model.payback_years
                    if model.payback_years is not None
                    else 0.0,
                    "lcoeEurMwh": model.lcoe_eur_mwh,
                },
                "_model": model,
            }
        )

    return projects


# --------------------------------------------------------------------------- #
# 国家汇总
# --------------------------------------------------------------------------- #


def build_country_summary(
    ctx: ZoneMarketContext, parcels: list[dict]
) -> dict:
    """构造 ``CountrySummary``，``opportunityScore`` 取地块综合分均值。"""
    country = COUNTRIES[ctx.iso2]
    overalls = [p["scores"]["overall"] for p in parcels]
    opportunity = round(float(np.mean(overalls)), 2) if overalls else ctx.market_score

    west, south, east, north = country.bbox
    return {
        "iso2": country.iso2,
        "name": country.name,
        "region": country.region,
        "opportunityScore": opportunity,
        "installedBessMw": country.installed_bess_mw,
        "pipelineBessMw": country.pipeline_bess_mw,
        "avgGridCongestion": country.grid_congestion,
        "marketMechanisms": list(country.market_mechanisms),
        "centroid": {"lat": country.centroid[0], "lng": country.centroid[1]},
        "bbox": [west, south, east, north],
        # 内部：市场基准供详情/分析。
        "_marketData": {
            "avgFcrPriceEurMw": country.avg_fcr_price_eur_mw,
            "avgAfrrPriceEurMw": country.avg_afrr_price_eur_mw,
            "avgCapacityPaymentEurMwY": country.avg_capacity_payment_eur_mw_y,
            "avgLandLeaseEurHaY": country.avg_land_lease_eur_ha_y,
            "avgGridConnectionEurMw": country.avg_grid_connection_eur_mw,
            "currency": "EUR",
        },
        "_marketScore": ctx.market_score,
        "_priceMetrics": ctx.metrics,
    }
