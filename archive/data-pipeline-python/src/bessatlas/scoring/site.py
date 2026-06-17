"""选址侧五维评分。

均输出 0–100，越高越有利于独立储能开发：
- Grid Connection Score：并网可行性（距离、电压、可用容量、拥堵）；
- Land Suitability Score：土地适宜性（面积、用地类型、可得性）；
- Permitting Risk Score：许可风险（时长越短、流程越清晰得分越高）；
- Community Sentiment Score：社区接受度；
- Environmental Constraint Score：环境约束（约束越少得分越高）。

函数均接受原始数值/类别输入，便于在国家级与地块级复用并单独测试。
"""

from __future__ import annotations

from .common import clamp, scale_linear, scale_linear_inverse

# --------------------------------------------------------------------------- #
# 类别映射表
# --------------------------------------------------------------------------- #

_CONGESTION_SCORE = {"low": 100.0, "medium": 60.0, "high": 25.0}

#: 用地类型对储能选址的适宜度（工业/棕地最佳，农用地一般）。
_LAND_USE_SCORE = {
    "industrial": 100.0,
    "brownfield": 90.0,
    "mixed": 65.0,
    "agricultural": 45.0,
}

#: 用地类型对社区接受度的修正（工业区改造阻力小）。
_LAND_USE_COMMUNITY_MODIFIER = {
    "industrial": 8.0,
    "brownfield": 6.0,
    "mixed": 0.0,
    "agricultural": -8.0,
}

_SEVERITY_PENALTY = {"low": 8.0, "medium": 20.0, "high": 40.0}


# --------------------------------------------------------------------------- #
# Grid Connection Score
# --------------------------------------------------------------------------- #


def grid_connection_score(
    nearest_substation_km: float,
    substation_voltage_kv: float,
    available_capacity_mw: float,
    congestion_level: str,
) -> float:
    """并网连接评分（0–100）。

    Args:
        nearest_substation_km: 到最近变电站距离 km（越近越好）。
        substation_voltage_kv: 最近变电站电压 kV（越高越易消纳大功率）。
        available_capacity_mw: 报告的可用并网容量 MW（越多越好）。
        congestion_level: 电网拥堵等级 ``low|medium|high``。

    Returns:
        并网评分。
    """
    # 距离：0 km 满分，20 km 归零。
    distance_score = scale_linear_inverse(nearest_substation_km, 0.0, 20.0)
    # 电压：50 kV 偏低，380 kV 顶级。
    voltage_score = scale_linear(substation_voltage_kv, 50.0, 380.0)
    # 可用容量：0 MW 归零，200 MW 满分。
    capacity_score = scale_linear(available_capacity_mw, 0.0, 200.0)
    congestion_score = _CONGESTION_SCORE.get(congestion_level, 50.0)

    score = (
        0.35 * distance_score
        + 0.20 * voltage_score
        + 0.20 * capacity_score
        + 0.25 * congestion_score
    )
    return round(clamp(score), 2)


# --------------------------------------------------------------------------- #
# Land Suitability Score
# --------------------------------------------------------------------------- #


def land_suitability_score(
    area_ha: float,
    land_use: str,
    land_availability: float,
) -> float:
    """土地适宜性评分（0–100）。

    Args:
        area_ha: 地块面积（公顷）。BESS 选址需足够但过大无额外收益。
        land_use: 用地类型 ``industrial|brownfield|mixed|agricultural``。
        land_availability: 区域土地可得性 0–1（来自国家画像）。

    Returns:
        土地适宜性评分。
    """
    # 面积：1 ha 偏小，5 ha 起步足够（2h/4h、数十 MW 项目）。
    # 采用饱和曲线：到 5 ha 达满分，之后不再加分。
    area_score = scale_linear(area_ha, 1.0, 5.0)
    use_score = _LAND_USE_SCORE.get(land_use, 50.0)
    availability_score = clamp(land_availability * 100.0)

    score = 0.30 * area_score + 0.40 * use_score + 0.30 * availability_score
    return round(clamp(score), 2)


# --------------------------------------------------------------------------- #
# Permitting Risk Score
# --------------------------------------------------------------------------- #


def permitting_risk_score(
    avg_permitting_months: float,
    grid_operator_count: int,
) -> float:
    """许可风险评分（0–100，越高代表风险越低/越易获批）。

    Args:
        avg_permitting_months: 平均许可时长（月），越短越好。
        grid_operator_count: 需协调的电网运营商数量，越多协调成本越高。

    Returns:
        许可评分。
    """
    # 时长：6 个月接近最佳，30 个月极差。
    timeline_score = scale_linear_inverse(avg_permitting_months, 6.0, 30.0)
    # 运营商数量：1 家最佳，10 家最差（协调复杂度）。
    coordination_score = scale_linear_inverse(float(grid_operator_count), 1.0, 10.0)

    score = 0.75 * timeline_score + 0.25 * coordination_score
    return round(clamp(score), 2)


# --------------------------------------------------------------------------- #
# Community Sentiment Score
# --------------------------------------------------------------------------- #


def community_sentiment_score(
    community_acceptance: float,
    land_use: str = "mixed",
) -> float:
    """社区接受度评分（0–100）。

    Args:
        community_acceptance: 区域基础接受度 0–1。
        land_use: 用地类型，用于修正（工业区阻力更小）。

    Returns:
        社区评分。
    """
    base = clamp(community_acceptance * 100.0)
    modifier = _LAND_USE_COMMUNITY_MODIFIER.get(land_use, 0.0)
    return round(clamp(base + modifier), 2)


# --------------------------------------------------------------------------- #
# Environmental Constraint Score
# --------------------------------------------------------------------------- #


def environmental_constraint_score(
    environmental_pressure: float,
    constraint_severities: list[str] | None = None,
) -> float:
    """环境约束评分（0–100，越高代表约束越少/越可开发）。

    Args:
        environmental_pressure: 区域环境压力 0–1（越高越受限）。
        constraint_severities: 地块具体约束的严重度列表
            （``low|medium|high``），每项按 :data:`_SEVERITY_PENALTY` 扣分。

    Returns:
        环境评分。
    """
    # 基础分：压力越低分越高。
    base = clamp((1.0 - environmental_pressure) * 100.0)
    penalty = 0.0
    if constraint_severities:
        penalty = sum(
            _SEVERITY_PENALTY.get(sev, 0.0) for sev in constraint_severities
        )
    return round(clamp(base - penalty), 2)
