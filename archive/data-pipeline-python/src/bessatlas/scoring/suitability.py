"""BESS Suitability Score —— 综合适宜度评分。

将六个维度按 :class:`config.SuitabilityWeights` 加权求和得到总分（0–100）。

注意维度与 docs/API_SPEC.md ``ScoreBreakdown`` 的映射：
- market         -> ScoreBreakdown.market
- grid           -> ScoreBreakdown.grid
- land           -> ScoreBreakdown.land
- permitting+community -> ScoreBreakdown.regulatory（合并为监管/许可维度）
- environmental  -> ScoreBreakdown.environmental
- overall        -> ScoreBreakdown.overall（= BESS Suitability Score）
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config import DEFAULT_WEIGHTS, SuitabilityWeights
from .common import clamp


@dataclass
class SuitabilityResult:
    """六维评分与综合结果。

    ``regulatory`` 为 ``permitting`` 与 ``community`` 的加权合成，
    用于直接填充 API 的 ``ScoreBreakdown.regulatory``。
    """

    market: float
    grid: float
    land: float
    permitting: float
    community: float
    environmental: float
    regulatory: float
    overall: float

    def to_score_breakdown(self) -> dict[str, float]:
        """转为符合 API_SPEC ``ScoreBreakdown`` 的字典。"""
        return {
            "grid": self.grid,
            "land": self.land,
            "regulatory": self.regulatory,
            "market": self.market,
            "environmental": self.environmental,
            "overall": self.overall,
        }

    def to_api_score_object(self) -> dict[str, float]:
        """Return docs/API_SPEC.md section 14.4 field names."""
        return {
            "market_revenue_score": self.market,
            "grid_connection_score": self.grid,
            "land_suitability_score": self.land,
            "permitting_risk_score": self.permitting,
            "community_sentiment_score": self.community,
            "environmental_constraint_score": self.environmental,
            "total_score": self.overall,
        }


#: regulatory = permitting 与 community 的合成权重（之和为 1）。
_PERMITTING_WEIGHT_IN_REGULATORY = 0.7
_COMMUNITY_WEIGHT_IN_REGULATORY = 0.3


def bess_suitability_score(
    market: float,
    grid: float,
    land: float,
    permitting: float,
    community: float,
    environmental: float,
    weights: SuitabilityWeights = DEFAULT_WEIGHTS,
) -> SuitabilityResult:
    """计算 BESS 综合适宜度。

    Args:
        market, grid, land, permitting, community, environmental: 各维度 0–100。
        weights: 维度权重（默认 :data:`config.DEFAULT_WEIGHTS`）。

    Returns:
        :class:`SuitabilityResult`，含合成的 ``regulatory`` 与 ``overall``。
    """
    overall = (
        weights.market * market
        + weights.grid * grid
        + weights.land * land
        + weights.permitting * permitting
        + weights.environmental * environmental
        + weights.community * community
    )
    regulatory = (
        _PERMITTING_WEIGHT_IN_REGULATORY * permitting
        + _COMMUNITY_WEIGHT_IN_REGULATORY * community
    )
    return SuitabilityResult(
        market=round(clamp(market), 2),
        grid=round(clamp(grid), 2),
        land=round(clamp(land), 2),
        permitting=round(clamp(permitting), 2),
        community=round(clamp(community), 2),
        environmental=round(clamp(environmental), 2),
        regulatory=round(clamp(regulatory), 2),
        overall=round(clamp(overall), 2),
    )
