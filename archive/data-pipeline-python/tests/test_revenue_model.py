"""收益模型单元测试。"""

from __future__ import annotations

from bessatlas.config import BessTechParams
from bessatlas.revenue_model import (
    RevenueModelInput,
    compare_durations,
    run_revenue_model,
)


def _base_input(duration: float = 2.0, spread: float = 80.0) -> RevenueModelInput:
    return RevenueModelInput(
        power_mw=50.0,
        duration_hours=duration,
        capture_spread_eur_mwh=spread,
        ancillary_eur_per_mw_y=100000.0,
    )


def test_energy_and_capex_relations():
    """能量 = 功率 × 时长；CAPEX = 能量 × 单位 CAPEX。"""
    result = run_revenue_model(_base_input(duration=4.0))
    assert result.energy_mwh == 200.0
    assert result.total_capex_eur == 200.0 * 250000.0


def test_cashflows_length_and_year0():
    """现金流应含建设年(0)与项目寿命年；第 0 年仅 CAPEX 流出。"""
    result = run_revenue_model(_base_input())
    assert len(result.cashflows) == 16  # year 0 + 15
    assert result.cashflows[0].year == 0
    assert result.cashflows[0].net_cashflow_eur < 0
    assert result.cashflows[0].revenue_eur == 0.0


def test_higher_spread_increases_npv():
    """价差越高 NPV 越高。"""
    low = run_revenue_model(_base_input(spread=40.0))
    high = run_revenue_model(_base_input(spread=120.0))
    assert high.npv_eur > low.npv_eur


def test_revenue_decomposition():
    """年收入应等于套利 + 辅助服务收入。"""
    result = run_revenue_model(_base_input())
    assert result.annual_revenue_eur == round(
        result.annual_arbitrage_eur + result.annual_ancillary_eur, 2
    )


def test_irr_none_when_never_profitable():
    """收入极低且无符号变化时 IRR 应为 None。"""
    params = BessTechParams(capex_eur_per_mwh=10_000_000.0)
    inp = RevenueModelInput(
        power_mw=10.0,
        duration_hours=2.0,
        capture_spread_eur_mwh=1.0,
        ancillary_eur_per_mw_y=0.0,
        params=params,
    )
    result = run_revenue_model(inp)
    assert result.npv_eur < 0
    assert result.irr_percent is None
    assert result.payback_years is None


def test_compare_durations_returns_both():
    """compare_durations 默认返回 2h 与 4h 两个结果。"""
    results = compare_durations(power_mw=50.0, capture_spread_eur_mwh=80.0)
    assert set(results) == {2.0, 4.0}
    assert results[4.0].energy_mwh == 2 * results[2.0].energy_mwh


def test_lcoe_positive():
    """LCOE 应为正数。"""
    result = run_revenue_model(_base_input())
    assert result.lcoe_eur_mwh > 0
