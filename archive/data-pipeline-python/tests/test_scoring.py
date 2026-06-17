"""评分模块单元测试。"""

from __future__ import annotations

import pytest

from bessatlas.config import DEFAULT_WEIGHTS, SuitabilityWeights
from bessatlas.scoring.common import scale_linear, scale_linear_inverse
from bessatlas.scoring.market import MarketScoreInput, market_revenue_score
from bessatlas.scoring.site import (
    community_sentiment_score,
    environmental_constraint_score,
    grid_connection_score,
    land_suitability_score,
    permitting_risk_score,
)
from bessatlas.scoring.suitability import bess_suitability_score


def test_weights_sum_to_one():
    """默认权重之和必须为 1，非法权重应报错。"""
    assert DEFAULT_WEIGHTS.market + DEFAULT_WEIGHTS.grid + DEFAULT_WEIGHTS.land + \
        DEFAULT_WEIGHTS.permitting + DEFAULT_WEIGHTS.environmental + \
        DEFAULT_WEIGHTS.community == pytest.approx(1.0)
    with pytest.raises(ValueError):
        SuitabilityWeights(market=0.9)


def test_scale_helpers_bounds():
    """线性映射应裁剪到 [0, 100] 并正确处理反向。"""
    assert scale_linear(5, 0, 10) == 50.0
    assert scale_linear(-5, 0, 10) == 0.0
    assert scale_linear(15, 0, 10) == 100.0
    assert scale_linear_inverse(0, 0, 10) == 100.0
    assert scale_linear_inverse(10, 0, 10) == 0.0
    # lo == hi 返回中性 50
    assert scale_linear(5, 5, 5) == 50.0


def test_grid_score_monotonic_distance():
    """距离越近并网评分越高。"""
    near = grid_connection_score(1.0, 220, 150, "low")
    far = grid_connection_score(15.0, 220, 150, "low")
    assert near > far
    assert 0 <= far <= near <= 100


def test_grid_score_congestion_effect():
    """高拥堵应降低并网评分。"""
    low = grid_connection_score(5.0, 220, 100, "low")
    high = grid_connection_score(5.0, 220, 100, "high")
    assert low > high


def test_land_score_land_use_ranking():
    """工业用地评分应高于农业用地。"""
    industrial = land_suitability_score(5.0, "industrial", 0.6)
    agricultural = land_suitability_score(5.0, "agricultural", 0.6)
    assert industrial > agricultural


def test_permitting_score_shorter_is_better():
    """许可时长越短评分越高。"""
    fast = permitting_risk_score(6.0, 2)
    slow = permitting_risk_score(28.0, 8)
    assert fast > slow


def test_community_land_use_modifier():
    """工业用地的社区评分应高于农业用地（同基础接受度）。"""
    industrial = community_sentiment_score(0.6, "industrial")
    agricultural = community_sentiment_score(0.6, "agricultural")
    assert industrial > agricultural


def test_environmental_constraints_penalty():
    """高严重度约束应显著降低环境评分。"""
    clean = environmental_constraint_score(0.3, [])
    constrained = environmental_constraint_score(0.3, ["high", "high"])
    assert clean > constrained
    assert constrained >= 0  # 不会低于 0


def test_market_score_increases_with_spread():
    """价差越大市场评分越高。"""

    def make(spread: float) -> MarketScoreInput:
        return MarketScoreInput(
            capture_spread=spread,
            avg_daily_spread=spread * 1.5,
            volatility_index=50.0,
            high_price_hours=400,
            negative_price_hours=60,
            total_hours=8760,
            avg_fcr_price_eur_mw=90000,
            avg_afrr_price_eur_mw=65000,
            avg_capacity_payment_eur_mw_y=0,
        )

    low = market_revenue_score(make(35.0))
    high = market_revenue_score(make(110.0))
    assert high > low
    assert 0 <= low <= high <= 100


def test_suitability_breakdown_mapping():
    """综合评分应正确加权并映射到 API ScoreBreakdown。"""
    result = bess_suitability_score(
        market=80, grid=70, land=60, permitting=50, community=40, environmental=30
    )
    # overall 在各维度之间
    assert 30 <= result.overall <= 80
    # regulatory = 0.7*permitting + 0.3*community = 0.7*50+0.3*40 = 47
    assert result.regulatory == pytest.approx(47.0, abs=0.01)
    breakdown = result.to_score_breakdown()
    assert set(breakdown) == {
        "grid",
        "land",
        "regulatory",
        "market",
        "environmental",
        "overall",
    }


def test_suitability_all_max_is_100():
    """所有维度满分时综合分应为 100。"""
    result = bess_suitability_score(100, 100, 100, 100, 100, 100)
    assert result.overall == pytest.approx(100.0)
