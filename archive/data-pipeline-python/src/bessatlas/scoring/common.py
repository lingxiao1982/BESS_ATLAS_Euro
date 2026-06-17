"""评分通用工具：归一化与裁剪。

所有维度评分统一输出 0–100，便于加权综合与前端展示。
"""

from __future__ import annotations


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """将数值裁剪到 ``[low, high]``。"""
    return max(low, min(high, value))


def scale_linear(value: float, lo: float, hi: float) -> float:
    """线性映射：``value`` 从 ``[lo, hi]`` 映射到 ``[0, 100]``，越大越好。

    超出区间将被裁剪。``lo == hi`` 时返回 50（中性）以避免除零。
    """
    if hi == lo:
        return 50.0
    return clamp((value - lo) / (hi - lo) * 100.0)


def scale_linear_inverse(value: float, lo: float, hi: float) -> float:
    """线性反向映射：``value`` 越小得分越高（用于成本、风险、时长等指标）。

    ``value <= lo`` 得 100，``value >= hi`` 得 0。
    """
    if hi == lo:
        return 50.0
    return clamp((hi - value) / (hi - lo) * 100.0)
