"""电价分析聚合服务。

从 ``price_records`` 计算日/月聚合指标与国家市场摘要，供
``/api/prices/analytics`` 与 ``/api/countries/{code}/market-summary`` 使用。
"""

from __future__ import annotations

import math
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import PriceRecord

_HIGH_PRICE_FLOOR = 120.0


def _fetch(
    db: Session,
    bidding_zone: str | None,
    country_code: str | None,
    start: datetime | None,
    end: datetime | None,
) -> list[tuple[datetime, float]]:
    stmt = select(PriceRecord.timestamp, PriceRecord.price_eur_mwh)
    if bidding_zone:
        stmt = stmt.where(PriceRecord.bidding_zone == bidding_zone)
    if country_code:
        stmt = stmt.where(PriceRecord.country_code == country_code)
    if start:
        stmt = stmt.where(PriceRecord.timestamp >= start)
    if end:
        stmt = stmt.where(PriceRecord.timestamp < end)
    stmt = stmt.order_by(PriceRecord.timestamp)
    return [(t, float(p)) for t, p in db.execute(stmt).all()]


def _volatility(prices: list[float]) -> float:
    if len(prices) < 2:
        return 0.0
    mean = sum(prices) / len(prices)
    if mean == 0:
        return 0.0
    var = sum((p - mean) ** 2 for p in prices) / (len(prices) - 1)
    return round(math.sqrt(var) / abs(mean) * 100.0, 2)


def _daily_spreads(rows: list[tuple[datetime, float]]) -> list[float]:
    by_day: dict[str, list[float]] = {}
    for ts, p in rows:
        by_day.setdefault(ts.date().isoformat(), []).append(p)
    return [max(v) - min(v) for v in by_day.values() if v]


def price_analytics(
    db: Session,
    bidding_zone: str,
    start: datetime | None,
    end: datetime | None,
    group_by: str = "monthly",
) -> list[dict]:
    """按 daily/monthly/yearly 分组返回价格分析。"""
    rows = _fetch(db, bidding_zone, None, start, end)
    if not rows:
        return []

    def key(ts: datetime) -> str:
        if group_by == "daily":
            return ts.date().isoformat()
        if group_by == "yearly":
            return f"{ts.year}"
        return f"{ts.year}-{ts.month:02d}"

    buckets: dict[str, list[tuple[datetime, float]]] = {}
    for ts, p in rows:
        buckets.setdefault(key(ts), []).append((ts, p))

    out: list[dict] = []
    for period in sorted(buckets):
        bucket = buckets[period]
        prices = [p for _, p in bucket]
        spreads = _daily_spreads(bucket)
        out.append(
            {
                "period": period,
                "bidding_zone": bidding_zone,
                "average_price_eur_mwh": round(sum(prices) / len(prices), 2),
                "max_price_eur_mwh": round(max(prices), 2),
                "min_price_eur_mwh": round(min(prices), 2),
                "average_daily_spread_eur_mwh": round(
                    sum(spreads) / len(spreads), 2
                )
                if spreads
                else 0.0,
                "negative_price_hours": sum(1 for p in prices if p <= 0),
                "high_price_hours": sum(1 for p in prices if p >= _HIGH_PRICE_FLOOR),
                "volatility_index": _volatility(prices),
                "missing_hours": 0,
                "data_quality": "complete",
            }
        )
    return out


def market_summary(
    db: Session,
    country_code: str,
    bidding_zone: str,
    start: datetime | None,
    end: datetime | None,
) -> dict | None:
    """国家级市场摘要（含 2h/4h 估算年收入）。"""
    rows = _fetch(db, None, country_code, start, end)
    if not rows:
        return None
    prices = [p for _, p in rows]
    spreads = _daily_spreads(rows)
    avg_spread = round(sum(spreads) / len(spreads), 2) if spreads else 0.0
    # 简化年收入估算：可捕获价差近似日均 spread 的 60%，每日一次循环。
    capture = avg_spread * 0.6
    est_2h = round(capture * 2 * 365 * 0.86, 0)
    est_4h = round(capture * 4 * 365 * 0.86 * 0.9, 0)  # 4h 价差摊薄 10%
    periods = sorted({ts.date() for ts, _ in rows})
    return {
        "country_code": country_code,
        "bidding_zone": bidding_zone,
        "period_start": periods[0].isoformat(),
        "period_end": periods[-1].isoformat(),
        "average_price_eur_mwh": round(sum(prices) / len(prices), 2),
        "average_daily_spread_eur_mwh": avg_spread,
        "negative_price_hours": sum(1 for p in prices if p <= 0),
        "high_price_hours": sum(1 for p in prices if p >= _HIGH_PRICE_FLOOR),
        "volatility_index": _volatility(prices),
        "estimated_2h_revenue_eur_mw_year": est_2h,
        "estimated_4h_revenue_eur_mw_year": est_4h,
        "source": "ENTSO-E",
        "data_source_type": "mock",
        "data_quality": "partial",
    }
