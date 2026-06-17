"""价格指标单元测试。"""

from __future__ import annotations

import pandas as pd
import pytest

from bessatlas.price_metrics import (
    coefficient_of_variation,
    compute_daily_metrics,
    compute_monthly_metrics,
    summarize_zone_metrics,
)


def test_daily_metrics_known_values(sample_prices):
    """已知构造数据应得到确定的 spread 与窗口小时数。"""
    daily = compute_daily_metrics(sample_prices)
    assert len(daily) == 3  # 3 天
    row = daily.iloc[0]
    # 每天 max=200, min=-10 -> spread=210
    assert row["max_price"] == 200.0
    assert row["min_price"] == -10.0
    assert row["daily_spread"] == 210.0
    # 每天 1 个负电价小时、1 个高电价小时（默认 high_floor=120）
    assert row["negative_price_hours"] == 1
    assert row["high_price_hours"] == 1


def test_monthly_metrics_aggregation(sample_prices):
    """3 天同月应聚合为 1 行，负/高电价小时为 3 天求和。"""
    monthly = compute_monthly_metrics(sample_prices)
    assert len(monthly) == 1
    row = monthly.iloc[0]
    assert row["month"] == "2025-01"
    assert row["negative_price_hours"] == 3
    assert row["high_price_hours"] == 3
    assert row["monthly_max_spread"] == 210.0


def test_summarize_zone_metrics_keys(sample_prices):
    """汇总应包含全部预期键且数值合理。"""
    summary = summarize_zone_metrics(sample_prices)
    expected_keys = {
        "mean_price",
        "avg_daily_spread",
        "avg_monthly_spread",
        "negative_price_hours",
        "high_price_hours",
        "volatility_index",
        "capture_spread",
    }
    assert expected_keys <= set(summary)
    assert summary["negative_price_hours"] == 3
    assert summary["high_price_hours"] == 3
    assert summary["avg_daily_spread"] == 210.0
    # capture_spread 应为正（高价窗口 > 低价窗口）
    assert summary["capture_spread"] > 0


def test_empty_input_returns_empty_frames():
    """空输入应返回结构化空结果而非报错。"""
    empty = pd.DataFrame(columns=["timestamp", "price_eur_mwh"])
    assert compute_daily_metrics(empty).empty
    assert compute_monthly_metrics(empty).empty
    summary = summarize_zone_metrics(empty)
    assert summary["mean_price"] == 0.0


def test_missing_columns_raises():
    """缺列应抛出 ValueError。"""
    bad = pd.DataFrame({"foo": [1, 2]})
    with pytest.raises(ValueError):
        compute_daily_metrics(bad)


def test_coefficient_of_variation_edge_cases():
    """变异系数：样本不足或均值为 0 返回 0。"""
    assert coefficient_of_variation([5.0]) == 0.0
    assert coefficient_of_variation([1.0, -1.0]) == 0.0  # 均值 0
    cv = coefficient_of_variation([10.0, 20.0, 30.0])
    assert cv > 0
