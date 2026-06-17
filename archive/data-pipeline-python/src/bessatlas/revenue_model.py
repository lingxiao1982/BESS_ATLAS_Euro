"""2h / 4h 独立储能简化收益模型。

基于电价套利价差与辅助服务基准，估算项目年收入、现金流、NPV、IRR、
回收期与 LCOE。模型为“简化版”：单一每日套利循环 + 线性衰减 + 固定辅助
服务收入，用于早期选址筛选与前端财务面板演示，非投资级测算。
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .config import DEFAULT_BESS_PARAMS, BessTechParams


@dataclass
class RevenueModelInput:
    """收益模型输入。"""

    power_mw: float
    duration_hours: float  # 2 或 4
    capture_spread_eur_mwh: float  # 可捕获套利价差（来自价格指标）
    #: 辅助服务 + 容量年收入潜力（EUR/MW/年），按分配系数计入
    ancillary_eur_per_mw_y: float = 0.0
    #: 辅助服务收入分配系数（独立套利电站通常只投部分容量到调频）
    ancillary_allocation: float = 0.3
    params: BessTechParams = field(default_factory=lambda: DEFAULT_BESS_PARAMS)


@dataclass
class AnnualCashflow:
    """单年现金流（与 API_SPEC ``AnnualCashflow`` 对齐）。"""

    year: int
    revenue_eur: float
    opex_eur: float
    capex_eur: float
    net_cashflow_eur: float
    cumulative_npv_eur: float


@dataclass
class RevenueModelResult:
    """收益模型输出。"""

    power_mw: float
    duration_hours: float
    energy_mwh: float
    total_capex_eur: float
    annual_revenue_eur: float  # 第 1 年
    annual_opex_eur: float
    annual_arbitrage_eur: float
    annual_ancillary_eur: float
    npv_eur: float
    irr_percent: float | None
    payback_years: float | None
    lcoe_eur_mwh: float
    cashflows: list[AnnualCashflow]


def _annual_arbitrage_revenue(
    energy_mwh: float, inp: RevenueModelInput, year_index: int
) -> float:
    """第 ``year_index``（1-based）年的套利收入。

    收入 = 可放电能量 × 价差 × 年循环数 × 往返效率 × 可用率 ×（1-衰减）^(年-1)。
    其中“可放电能量”计入往返效率损耗（充入更多、放出较少）。
    """
    p = inp.params
    degradation = (1.0 - p.degradation_percent_y / 100.0) ** (year_index - 1)
    return (
        energy_mwh
        * inp.capture_spread_eur_mwh
        * p.annual_cycles
        * p.round_trip_efficiency
        * p.availability
        * degradation
    )


def _annual_ancillary_revenue(inp: RevenueModelInput, year_index: int) -> float:
    """第 ``year_index`` 年的辅助服务/容量收入（按分配系数与可用率计）。"""
    p = inp.params
    return (
        inp.power_mw
        * inp.ancillary_eur_per_mw_y
        * inp.ancillary_allocation
        * p.availability
    )


def _npv(rate: float, cashflows: list[float]) -> float:
    """标准 NPV：``cashflows[0]`` 为第 0 年（建设期），其余逐年贴现。"""
    return float(sum(cf / (1.0 + rate) ** t for t, cf in enumerate(cashflows)))


def _irr(cashflows: list[float]) -> float | None:
    """用二分法求 IRR（年化），无符号变化或不收敛时返回 ``None``。"""
    # IRR 需要现金流存在正负号变化，否则无解。
    if not (min(cashflows) < 0 < max(cashflows)):
        return None

    def npv_at(rate: float) -> float:
        return _npv(rate, cashflows)

    low, high = -0.9, 2.0
    f_low, f_high = npv_at(low), npv_at(high)
    if f_low * f_high > 0:
        return None
    for _ in range(200):
        mid = (low + high) / 2.0
        f_mid = npv_at(mid)
        if abs(f_mid) < 1e-6:
            return round(mid * 100.0, 2)
        if f_low * f_mid < 0:
            high, f_high = mid, f_mid
        else:
            low, f_low = mid, f_mid
    return round((low + high) / 2.0 * 100.0, 2)


def run_revenue_model(inp: RevenueModelInput) -> RevenueModelResult:
    """运行简化收益模型，返回完整结果与逐年现金流。

    Args:
        inp: :class:`RevenueModelInput`。

    Returns:
        :class:`RevenueModelResult`。
    """
    p = inp.params
    energy_mwh = inp.power_mw * inp.duration_hours
    total_capex = energy_mwh * p.capex_eur_per_mwh
    annual_opex = inp.power_mw * p.opex_eur_per_mw_y
    discount_rate = p.discount_rate_percent / 100.0

    # 第 0 年：仅 CAPEX 流出。
    raw_cashflows: list[float] = [-total_capex]
    detailed: list[AnnualCashflow] = [
        AnnualCashflow(
            year=0,
            revenue_eur=0.0,
            opex_eur=0.0,
            capex_eur=round(total_capex, 2),
            net_cashflow_eur=round(-total_capex, 2),
            cumulative_npv_eur=round(-total_capex, 2),
        )
    ]

    year1_arbitrage = _annual_arbitrage_revenue(energy_mwh, inp, 1)
    year1_ancillary = _annual_ancillary_revenue(inp, 1)
    cumulative_npv = -total_capex

    for year in range(1, p.project_life_years + 1):
        arbitrage = _annual_arbitrage_revenue(energy_mwh, inp, year)
        ancillary = _annual_ancillary_revenue(inp, year)
        revenue = arbitrage + ancillary
        net = revenue - annual_opex
        raw_cashflows.append(net)
        cumulative_npv += net / (1.0 + discount_rate) ** year
        detailed.append(
            AnnualCashflow(
                year=year,
                revenue_eur=round(revenue, 2),
                opex_eur=round(annual_opex, 2),
                capex_eur=0.0,
                net_cashflow_eur=round(net, 2),
                cumulative_npv_eur=round(cumulative_npv, 2),
            )
        )

    npv = _npv(discount_rate, raw_cashflows)
    irr = _irr(raw_cashflows)
    payback = _payback_years(raw_cashflows)
    lcoe = _lcoe(total_capex, annual_opex, energy_mwh, inp)

    return RevenueModelResult(
        power_mw=inp.power_mw,
        duration_hours=inp.duration_hours,
        energy_mwh=energy_mwh,
        total_capex_eur=round(total_capex, 2),
        annual_revenue_eur=round(year1_arbitrage + year1_ancillary, 2),
        annual_opex_eur=round(annual_opex, 2),
        annual_arbitrage_eur=round(year1_arbitrage, 2),
        annual_ancillary_eur=round(year1_ancillary, 2),
        npv_eur=round(npv, 2),
        irr_percent=irr,
        payback_years=payback,
        lcoe_eur_mwh=round(lcoe, 2),
        cashflows=detailed,
    )


def _payback_years(cashflows: list[float]) -> float | None:
    """简单（未贴现）回收期，线性插值到月；不可回收返回 ``None``。"""
    cumulative = cashflows[0]  # 负的 CAPEX
    for year in range(1, len(cashflows)):
        prev = cumulative
        cumulative += cashflows[year]
        if cumulative >= 0:
            # 在第 year-1 与 year 之间线性插值。
            fraction = -prev / cashflows[year] if cashflows[year] != 0 else 0.0
            return round((year - 1) + fraction, 2)
    return None


def _lcoe(
    total_capex: float,
    annual_opex: float,
    energy_mwh: float,
    inp: RevenueModelInput,
) -> float:
    """简化 LCOE（EUR/MWh）：贴现总成本 / 贴现总放电量。"""
    p = inp.params
    discount_rate = p.discount_rate_percent / 100.0
    disc_cost = total_capex
    disc_energy = 0.0
    for year in range(1, p.project_life_years + 1):
        degradation = (1.0 - p.degradation_percent_y / 100.0) ** (year - 1)
        discharged = (
            energy_mwh
            * p.annual_cycles
            * p.round_trip_efficiency
            * p.availability
            * degradation
        )
        disc_cost += annual_opex / (1.0 + discount_rate) ** year
        disc_energy += discharged / (1.0 + discount_rate) ** year
    return disc_cost / disc_energy if disc_energy > 0 else 0.0


def compare_durations(
    power_mw: float,
    capture_spread_eur_mwh: float,
    ancillary_eur_per_mw_y: float = 0.0,
    durations: tuple[float, ...] = (2.0, 4.0),
    params: BessTechParams = DEFAULT_BESS_PARAMS,
) -> dict[float, RevenueModelResult]:
    """对同一功率比较不同时长（默认 2h 与 4h）的收益模型结果。

    Returns:
        dict：时长(h) -> :class:`RevenueModelResult`。
    """
    results: dict[float, RevenueModelResult] = {}
    for d in durations:
        inp = RevenueModelInput(
            power_mw=power_mw,
            duration_hours=d,
            capture_spread_eur_mwh=capture_spread_eur_mwh,
            ancillary_eur_per_mw_y=ancillary_eur_per_mw_y,
            params=params,
        )
        results[d] = run_revenue_model(inp)
    return results
