"""BESS 选址评分服务 — Python port，与 ``packages/scoring-engine`` 契约一致。

输出 Score Object（API_SPEC §14.4）：六个 0–100 维度 + 加权 ``total_score``。
权重：market/grid 各 0.25，land/permitting 各 0.15，community/environmental 各 0.10。
"""

from __future__ import annotations

from dataclasses import dataclass

#: 各维度在 total_score 中的权重（与 TS DEFAULT_WEIGHTS / ACCEPTANCE §AC-SCORE-002 一致）。
WEIGHTS: dict[str, float] = {
    "market_revenue_score": 0.25,
    "grid_connection_score": 0.25,
    "land_suitability_score": 0.15,
    "permitting_risk_score": 0.15,
    "community_sentiment_score": 0.10,
    "environmental_constraint_score": 0.10,
}

_LAND_USE_SCORE = {
    "industrial": 100.0,
    "brownfield": 92.0,
    "mixed": 68.0,
    "agricultural": 45.0,
}


def _clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, v))


def _round(v: float, decimals: int = 2) -> float:
    factor = 10**decimals
    return round(v * factor + 1e-12) / factor


def _scale(value: float, lo: float, hi: float) -> float:
    if hi == lo:
        return 50.0
    return _clamp((value - lo) / (hi - lo) * 100.0)


def _scale_inv(value: float, lo: float, hi: float) -> float:
    return 100.0 - _scale(value, lo, hi)


@dataclass
class ScoreInputs:
    """评分输入（镜像 TS ``SiteScoringInput`` + API 扩展字段）。"""

    country_code: str = "DE"
    average_daily_spread_eur_mwh: float | None = None
    negative_price_hours: int | None = None
    high_price_hours: int | None = None
    volatility_index: float | None = None
    nearest_substation_distance_km: float | None = None
    possible_voltage_kv: int | None = None
    area_m2: float | None = None
    land_use: str = "mixed"
    environmental_restriction: bool = False
    community_sentiment_index: float | None = None
    permitting_months: float | None = None
    # API 扩展（TS 引擎未使用，保留向后兼容）
    grid_available_capacity_mw: float | None = None
    grid_congestion: str | None = None


def market_revenue_score(inp: ScoreInputs) -> float:
    """Market Revenue Score（TS ``marketRevenueScore`` port）。"""
    spread = _scale(inp.average_daily_spread_eur_mwh or 0.0, 40.0, 180.0)
    negative = _scale(float(inp.negative_price_hours or 0), 0.0, 450.0)
    high = _scale(float(inp.high_price_hours or 0), 0.0, 450.0)
    volatility = _scale(inp.volatility_index or 0.0, 20.0, 95.0)
    return _round(0.45 * spread + 0.2 * negative + 0.15 * high + 0.2 * volatility)


def grid_connection_score(inp: ScoreInputs) -> float:
    """Grid Connection Score（TS ``gridConnectionScore`` port）。"""
    distance = _scale_inv(inp.nearest_substation_distance_km or 20.0, 0.0, 20.0)
    voltage = _scale(float(inp.possible_voltage_kv or 50), 50.0, 380.0)
    return _round(0.65 * distance + 0.35 * voltage)


def land_suitability_score(inp: ScoreInputs) -> float:
    """Land Suitability Score（TS ``landSuitabilityScore`` port）。"""
    area_ha = (inp.area_m2 or 0.0) / 10000.0
    area_score = _scale(area_ha, 1.0, 6.0)
    use_score = _LAND_USE_SCORE.get(inp.land_use, 68.0)
    return _round(0.45 * area_score + 0.55 * use_score)


def permitting_risk_score(inp: ScoreInputs) -> float:
    """Permitting Risk Score（TS ``permittingRiskScore`` port）。"""
    return _round(_scale_inv(inp.permitting_months or 18.0, 6.0, 30.0))


def community_sentiment_score(inp: ScoreInputs) -> float:
    """Community Sentiment Score（TS ``communitySentimentScore`` port）。"""
    normalized = ((inp.community_sentiment_index or 0.0) + 1.0) / 2.0
    land_bonus = (
        8.0
        if inp.land_use in ("industrial", "brownfield")
        else 0.0
    )
    return _round(_clamp(normalized * 100.0 + land_bonus))


def environmental_constraint_score(inp: ScoreInputs) -> float:
    """Environmental Constraint Score（TS ``environmentalConstraintScore`` port）。"""
    return 35.0 if inp.environmental_restriction else 90.0


def compute_scores(inp: ScoreInputs) -> dict[str, float]:
    """计算 Score Object，返回含 ``total_score`` 的字典。"""
    scores_without_total = {
        "market_revenue_score": market_revenue_score(inp),
        "grid_connection_score": grid_connection_score(inp),
        "land_suitability_score": land_suitability_score(inp),
        "permitting_risk_score": permitting_risk_score(inp),
        "community_sentiment_score": community_sentiment_score(inp),
        "environmental_constraint_score": environmental_constraint_score(inp),
    }
    total = sum(scores_without_total[k] * WEIGHTS[k] for k in WEIGHTS)
    scores_without_total["total_score"] = _round(total)
    return scores_without_total


def score_data_quality(inp: ScoreInputs) -> str:
    """缺失任一 TS 契约字段时标记 partial。"""
    required = (
        "average_daily_spread_eur_mwh",
        "negative_price_hours",
        "high_price_hours",
        "volatility_index",
        "nearest_substation_distance_km",
        "possible_voltage_kv",
        "area_m2",
        "land_use",
        "environmental_restriction",
        "community_sentiment_index",
        "permitting_months",
    )
    for name in required:
        if getattr(inp, name) is None:
            return "partial"
    return "complete"


def explain_scores(inp: ScoreInputs, scores: dict) -> list[str]:
    """生成可读的评分解释（与 TS ``bessSuitabilityScore`` explanations 对齐并扩展）。"""
    out = [
        "Market score reflects day-ahead spread, negative/high price hours and volatility.",
        "Grid score reflects substation distance and possible voltage level.",
    ]
    if inp.environmental_restriction:
        out.append("Environmental score is reduced when restrictions are flagged.")
    else:
        out.append("Environmental score assumes no major restriction flagged.")
    if scores["market_revenue_score"] >= 70:
        out.append("Market opportunity is above average for arbitrage screening.")
    if scores["grid_connection_score"] < 50:
        out.append("Grid access may require DSO pre-check before proceeding.")
    return out


def bess_suitability_score(inp: ScoreInputs) -> dict:
    """完整评分结果（镜像 TS ``bessSuitabilityScore`` 返回结构）。"""
    scores = compute_scores(inp)
    return {
        "scores": scores,
        "weights": WEIGHTS,
        "explanations": explain_scores(inp, scores),
        "data_quality": score_data_quality(inp),
    }
