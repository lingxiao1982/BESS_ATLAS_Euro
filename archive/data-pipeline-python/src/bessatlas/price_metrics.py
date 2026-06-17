"""日前电价衍生指标。

基于逐小时电价计算储能商业价值最相关的指标：
- daily spread / monthly spread：套利价差，直接决定 BESS 套利收益；
- negative price hours：低/负电价小时，廉价充电窗口；
- high price hours：高电价小时，高价放电窗口；
- volatility index：价格波动率（变异系数），波动越大套利机会越多。

输入约定：DataFrame 含 ``timestamp``（UTC tz-aware）与 ``price_eur_mwh``。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import DEFAULT_THRESHOLDS, PriceThresholds

_REQUIRED_COLUMNS = {"timestamp", "price_eur_mwh"}


def _validate(prices: pd.DataFrame) -> None:
    missing = _REQUIRED_COLUMNS - set(prices.columns)
    if missing:
        raise ValueError(f"价格数据缺少必要列: {sorted(missing)}")


def coefficient_of_variation(values: np.ndarray | pd.Series) -> float:
    """计算变异系数（std/|mean|）作为波动率代理，返回百分比。

    使用 ``|mean|`` 兜底，避免均价接近 0 或为负时结果失真；
    当样本不足 2 个或均价为 0 时返回 0.0。
    """
    arr = np.asarray(values, dtype=float)
    if arr.size < 2:
        return 0.0
    mean = float(np.mean(arr))
    if mean == 0.0:
        return 0.0
    # Volatility index formula required by docs/ACCEPTANCE.md AC-PRICE-004:
    # sample_standard_deviation(price_eur_mwh) / abs(mean_price_eur_mwh) * 100.
    return float(np.std(arr, ddof=1) / abs(mean) * 100.0)


def compute_daily_metrics(
    prices: pd.DataFrame, thresholds: PriceThresholds = DEFAULT_THRESHOLDS
) -> pd.DataFrame:
    """按本地日聚合计算每日指标。

    Args:
        prices: 逐小时电价（``timestamp`` 为 UTC tz-aware）。
        thresholds: 负/高电价阈值。

    Returns:
        每日一行的 DataFrame，列包括：
        ``date, mean_price, min_price, max_price, daily_spread,
        negative_price_hours, high_price_hours, std_price, volatility_index``。
    """
    _validate(prices)
    if prices.empty:
        return pd.DataFrame(
            columns=[
                "date",
                "mean_price",
                "min_price",
                "max_price",
                "daily_spread",
                "negative_price_hours",
                "high_price_hours",
                "std_price",
                "volatility_index",
                "missing_hours",
                "data_quality",
            ]
        )

    df = prices.copy()
    df["date"] = pd.to_datetime(df["timestamp"], utc=True).dt.date

    def _agg(group: pd.DataFrame) -> pd.Series:
        p = group["price_eur_mwh"]
        observed_hours = int(group["timestamp"].nunique())
        return pd.Series(
            {
                "mean_price": p.mean(),
                "min_price": p.min(),
                "max_price": p.max(),
                # daily spread = 当日最高与最低电价之差，等价于完美套利的单位毛利。
                "daily_spread": p.max() - p.min(),
                "negative_price_hours": int(
                    (p <= thresholds.negative_price_ceiling).sum()
                ),
                "high_price_hours": int((p >= thresholds.high_price_floor).sum()),
                "std_price": p.std(ddof=1) if len(p) > 1 else 0.0,
                "volatility_index": coefficient_of_variation(p),
                "missing_hours": max(0, 24 - observed_hours),
                "data_quality": "complete" if observed_hours >= 24 else "partial",
            }
        )

    daily = (
        df.groupby("date", sort=True).apply(_agg, include_groups=False).reset_index()
    )
    daily["date"] = pd.to_datetime(daily["date"])
    # 仅对数值列取整，避免对 date 列触发无效 round 警告。
    numeric_cols = daily.select_dtypes(include="number").columns
    daily[numeric_cols] = daily[numeric_cols].round(4)
    return daily


def compute_monthly_metrics(
    prices: pd.DataFrame, thresholds: PriceThresholds = DEFAULT_THRESHOLDS
) -> pd.DataFrame:
    """按月聚合计算每月指标。

    ``monthly_spread`` 同时给出两种口径：
    - ``avg_daily_spread``：当月每日 spread 的均值（反映可重复套利收益）；
    - ``monthly_max_spread``：当月最高价减最低价（反映极端套利机会）。

    Returns:
        每月一行的 DataFrame。
    """
    _validate(prices)
    columns = [
        "month",
        "mean_price",
        "avg_daily_spread",
        "monthly_max_spread",
        "negative_price_hours",
        "high_price_hours",
        "volatility_index",
    ]
    if prices.empty:
        return pd.DataFrame(columns=columns)

    daily = compute_daily_metrics(prices, thresholds)

    df = prices.copy()
    # 先去除时区再转 period，避免 "drop timezone" 警告。
    df["month"] = (
        pd.to_datetime(df["timestamp"], utc=True).dt.tz_convert(None).dt.to_period("M")
    )
    daily["month"] = daily["date"].dt.to_period("M")

    hourly_grp = df.groupby("month", sort=True)["price_eur_mwh"]
    daily_grp = daily.groupby("month", sort=True)

    monthly = pd.DataFrame(
        {
            "mean_price": hourly_grp.mean(),
            "avg_daily_spread": daily_grp["daily_spread"].mean(),
            "monthly_max_spread": hourly_grp.max() - hourly_grp.min(),
            "negative_price_hours": daily_grp["negative_price_hours"].sum(),
            "high_price_hours": daily_grp["high_price_hours"].sum(),
            "volatility_index": hourly_grp.apply(coefficient_of_variation),
        }
    ).reset_index()
    monthly["month"] = monthly["month"].astype(str)
    return monthly.round(4)


def summarize_zone_metrics(
    prices: pd.DataFrame, thresholds: PriceThresholds = DEFAULT_THRESHOLDS
) -> dict[str, float]:
    """汇总整个周期的竞价区级指标，供 Market Revenue Score 使用。

    Returns:
        dict，键包括：
        ``mean_price, avg_daily_spread, avg_monthly_spread,
        negative_price_hours, high_price_hours, volatility_index,
        capture_spread``（高电价均值 - 低电价均值，更稳健的套利价差）。
    """
    _validate(prices)
    if prices.empty:
        return {
            "mean_price": 0.0,
            "avg_daily_spread": 0.0,
            "avg_monthly_spread": 0.0,
            "negative_price_hours": 0,
            "high_price_hours": 0,
            "volatility_index": 0.0,
            "capture_spread": 0.0,
        }

    daily = compute_daily_metrics(prices, thresholds)
    monthly = compute_monthly_metrics(prices, thresholds)
    p = prices["price_eur_mwh"]

    # capture_spread：用日内“最高 4 小时均值 - 最低 4 小时均值”的全周期均值，
    # 比单点 max-min 更贴近真实 BESS 可捕获的套利价差。
    capture = _avg_topk_bottomk_spread(prices, k=4)

    return {
        "mean_price": float(p.mean()),
        "avg_daily_spread": float(daily["daily_spread"].mean()),
        "avg_monthly_spread": float(monthly["avg_daily_spread"].mean()),
        "negative_price_hours": int(daily["negative_price_hours"].sum()),
        "high_price_hours": int(daily["high_price_hours"].sum()),
        "volatility_index": float(coefficient_of_variation(p)),
        "capture_spread": float(capture),
    }


def _avg_topk_bottomk_spread(prices: pd.DataFrame, k: int = 4) -> float:
    """每日最高 k 小时均价与最低 k 小时均价之差，再对所有天取均值。

    这是 2h/4h BESS 实际可捕获套利价差的更现实代理（避免被单一异常点放大）。
    """
    df = prices.copy()
    df["date"] = pd.to_datetime(df["timestamp"], utc=True).dt.date
    spreads: list[float] = []
    for _, group in df.groupby("date"):
        p = group["price_eur_mwh"].sort_values()
        kk = min(k, len(p) // 2) if len(p) >= 2 else 1
        if kk < 1:
            continue
        low = p.iloc[:kk].mean()
        high = p.iloc[-kk:].mean()
        spreads.append(float(high - low))
    return float(np.mean(spreads)) if spreads else 0.0
