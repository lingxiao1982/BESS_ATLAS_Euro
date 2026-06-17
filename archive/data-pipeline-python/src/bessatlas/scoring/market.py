"""Market Revenue Score —— 市场收益评分。

衡量某竞价区对独立储能的“收入潜力”，由两部分构成：
1. 套利价值（arbitrage）：来自电价 spread、波动率、高/负电价小时；
2. 辅助服务与容量价值（ancillary）：来自 FCR / aFRR / 容量市场基准。

输出 0–100，越高代表收入机会越好。
"""

from __future__ import annotations

from dataclasses import dataclass

from .common import clamp, scale_linear


@dataclass
class MarketScoreInput:
    """Market Revenue Score 的输入。

    价格类字段通常来自 :func:`price_metrics.summarize_zone_metrics`，
    收益基准字段来自 :data:`config.Country`。
    """

    capture_spread: float  # EUR/MWh，可捕获套利价差（top/bottom-k）
    avg_daily_spread: float  # EUR/MWh
    volatility_index: float  # %（变异系数）
    high_price_hours: int  # 全周期高电价小时数
    negative_price_hours: int  # 全周期负/低电价小时数
    total_hours: int  # 全周期总小时数（用于归一）
    avg_fcr_price_eur_mw: float
    avg_afrr_price_eur_mw: float
    avg_capacity_payment_eur_mw_y: float


#: 套利与辅助服务在市场评分中的权重（之和为 1）。
_ARBITRAGE_WEIGHT = 0.65
_ANCILLARY_WEIGHT = 0.35


def _arbitrage_subscore(inp: MarketScoreInput) -> float:
    """套利子评分（0–100）。

    综合：可捕获价差（主导）、日均价差、波动率、充放电窗口充裕度。
    各分项的归一化区间依据 DE/NL/BE/AT 现实电价水平设定。
    """
    if inp.total_hours <= 0:
        return 0.0

    # 可捕获套利价差：30 EUR/MWh 偏弱，120 EUR/MWh 优秀。
    spread_score = scale_linear(inp.capture_spread, 30.0, 120.0)
    # 日均 max-min spread：50 弱，200 优。
    daily_spread_score = scale_linear(inp.avg_daily_spread, 50.0, 200.0)
    # 波动率（变异系数）：20% 弱，90% 优（波动越大套利越多）。
    vol_score = scale_linear(inp.volatility_index, 20.0, 90.0)

    # 充放电窗口充裕度：高/负电价小时占比，5% 已较好。
    window_ratio = (inp.high_price_hours + inp.negative_price_hours) / inp.total_hours
    window_score = scale_linear(window_ratio, 0.005, 0.10)

    return clamp(
        0.45 * spread_score
        + 0.25 * daily_spread_score
        + 0.20 * vol_score
        + 0.10 * window_score
    )


def _ancillary_subscore(inp: MarketScoreInput) -> float:
    """辅助服务 + 容量子评分（0–100）。

    将 FCR / aFRR / 容量支付折算为年度 EUR/MW 收入潜力后归一。
    区间：30k EUR/MW/年偏弱，180k 优秀。
    """
    annual_value = (
        inp.avg_fcr_price_eur_mw
        + inp.avg_afrr_price_eur_mw
        + inp.avg_capacity_payment_eur_mw_y
    )
    return scale_linear(annual_value, 30000.0, 180000.0)


def market_revenue_score(inp: MarketScoreInput) -> float:
    """计算 Market Revenue Score（0–100）。

    Args:
        inp: :class:`MarketScoreInput`。

    Returns:
        市场收益评分，保留 2 位小数。
    """
    score = (
        _ARBITRAGE_WEIGHT * _arbitrage_subscore(inp)
        + _ANCILLARY_WEIGHT * _ancillary_subscore(inp)
    )
    return round(clamp(score), 2)
