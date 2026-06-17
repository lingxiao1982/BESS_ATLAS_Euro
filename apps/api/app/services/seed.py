"""数据库 seed：写入国家主数据、电价、候选地块、电网资产与演示数据。

确定性：所有随机量由固定 seed 派生，保证可复现。电价优先从 data-pipeline
CSV 读取（若存在），否则使用内置轻量合成生成器，避免对外部文件的硬依赖。
所有 seed 数据标记 ``data_source_type="mock"`` 或 ``"estimated"``。
"""

from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..geo_utils import make_point
from ..common import risk_from_score, score_to_class
from ..config import get_settings
from ..models import (
    CandidateSite,
    Country,
    GridAsset,
    PipelineProject,
    PriceRecord,
    User,
)
from .financial import RevenueInput, calculate
from .scoring import ScoreInputs, compute_scores

_PERMITTING_MONTHS = {"DE": 14.0, "NL": 10.0, "BE": 12.0, "AT": 11.0}

# --------------------------------------------------------------------------- #
# 国家主数据
# --------------------------------------------------------------------------- #

COUNTRY_MASTER: list[dict] = [
    {
        "country_code": "DE",
        "country_name": "Germany",
        "bidding_zone": "DE-LU",
        "bidding_zone_eic": "10Y1001A1001A82H",
        "market_operator": "EPEX SPOT",
        "main_grid_operators": ["50Hertz", "TenneT", "Amprion", "TransnetBW"],
        "regulatory_summary": (
            "Early-stage BESS permitting depends on federal state, local land "
            "use, fire safety, noise and grid connection route."
        ),
        "centroid": (51.1657, 10.4515),
        "bbox": [5.87, 47.27, 15.04, 55.06],
        "congestion": "high",
        "base_price": 85.0,
    },
    {
        "country_code": "NL",
        "country_name": "Netherlands",
        "bidding_zone": "NL",
        "bidding_zone_eic": "10YNL----------L",
        "market_operator": "EPEX SPOT",
        "main_grid_operators": ["TenneT", "Liander", "Stedin", "Enexis"],
        "regulatory_summary": (
            "Severe grid congestion (netcongestie); connection queues and "
            "spatial planning are the key permitting bottlenecks."
        ),
        "centroid": (52.1326, 5.2913),
        "bbox": [3.36, 50.75, 7.23, 53.55],
        "congestion": "high",
        "base_price": 90.0,
    },
    {
        "country_code": "BE",
        "country_name": "Belgium",
        "bidding_zone": "BE",
        "bidding_zone_eic": "10YBE----------2",
        "market_operator": "EPEX SPOT / Nord Pool",
        "main_grid_operators": ["Elia", "Fluvius", "ORES"],
        "regulatory_summary": (
            "Capacity Remuneration Mechanism (CRM) supports revenue; permitting "
            "split across regions (Flanders/Wallonia/Brussels)."
        ),
        "centroid": (50.5039, 4.4699),
        "bbox": [2.51, 49.50, 6.41, 51.50],
        "congestion": "medium",
        "base_price": 88.0,
    },
    {
        "country_code": "AT",
        "country_name": "Austria",
        "bidding_zone": "AT",
        "bidding_zone_eic": "10YAT-APG------L",
        "market_operator": "EXAA / EPEX SPOT",
        "main_grid_operators": ["APG", "Netz Niederösterreich", "Energienetze Steiermark"],
        "regulatory_summary": (
            "Strong hydro balancing; alpine environmental constraints raise "
            "siting complexity in parts of the country."
        ),
        "centroid": (47.5162, 14.5501),
        "bbox": [9.53, 46.37, 17.16, 49.02],
        "congestion": "medium",
        "base_price": 82.0,
    },
]

_REGION_NAMES = {
    "DE": ["Bayern", "Nordrhein-Westfalen", "Brandenburg", "Niedersachsen"],
    "NL": ["Noord-Holland", "Groningen", "Noord-Brabant", "Flevoland"],
    "BE": ["Antwerpen", "Oost-Vlaanderen", "Hainaut", "Limburg"],
    "AT": ["Niederösterreich", "Steiermark", "Oberösterreich", "Burgenland"],
}
_LAND_USES = ["industrial", "brownfield", "mixed", "agricultural"]


# --------------------------------------------------------------------------- #
# 合成电价（内置回退）
# --------------------------------------------------------------------------- #


def _synthetic_prices(
    base_price: float, congestion: str, start: datetime, end: datetime, seed: int
) -> list[tuple[datetime, float]]:
    """轻量确定性逐小时电价（日内双峰 + 季节性 + 噪声 + 偶发负/尖峰）。"""
    rng = random.Random(seed)
    factor = {"low": 0.8, "medium": 1.0, "high": 1.25}[congestion]
    out: list[tuple[datetime, float]] = []
    cur = start.replace(minute=0, second=0, microsecond=0)
    while cur < end:
        h = cur.hour
        diurnal = (
            12.0 * math.sin((h - 7) / 24.0 * 2 * math.pi)
            + 18.0 * math.exp(-((h - 19) ** 2) / 6.0)
            - 14.0 * math.exp(-((h - 13) ** 2) / 8.0)
        )
        seasonal = 10.0 * math.cos((cur.month - 1) / 12.0 * 2 * math.pi)
        weekend = -8.0 if cur.weekday() >= 5 else 0.0
        noise = rng.gauss(0.0, 14.0 * factor)
        price = base_price + diurnal + seasonal + weekend + noise
        if 17 <= h <= 20 and rng.random() < 0.015:
            price += rng.uniform(80.0, 200.0)
        elif 11 <= h <= 15 and rng.random() < 0.03:
            price = rng.uniform(-40.0, -1.0)
        out.append((cur, round(price, 2)))
        cur += timedelta(hours=1)
    return out


def _load_pipeline_prices(
    csv_path: str, iso2: str, start: datetime, end: datetime
) -> list[tuple[datetime, float]] | None:
    """尝试从 data-pipeline CSV 读取某国电价并过滤区间；失败返回 None。"""
    try:
        import pandas as pd
        from pathlib import Path

        if not Path(csv_path).exists():
            return None
        df = pd.read_csv(csv_path)
        df = df[df["iso2"] == iso2]
        if df.empty:
            return None
        ts = pd.to_datetime(df["timestamp"], utc=True)
        mask = (ts >= pd.Timestamp(start)) & (ts < pd.Timestamp(end))
        df = df[mask.values]
        return [
            (t.to_pydatetime().replace(tzinfo=None), float(p))
            for t, p in zip(
                pd.to_datetime(df["timestamp"], utc=True).dt.tz_convert(None),
                df["price_eur_mwh"],
            )
        ]
    except Exception:
        return None


# --------------------------------------------------------------------------- #
# Seed 主流程
# --------------------------------------------------------------------------- #


def seed_all(
    db: Session,
    sites_per_country: int = 12,
    price_days: int = 90,
    reference_date: datetime | None = None,
    use_pipeline_csv: bool = True,
) -> dict:
    """幂等地填充数据库（已有数据则跳过）。返回统计。"""
    settings = get_settings()
    if db.scalar(select(func.count()).select_from(Country)):
        return {"skipped": True}

    end = (reference_date or datetime(2026, 6, 1, tzinfo=timezone.utc)).replace(
        minute=0, second=0, microsecond=0, tzinfo=None
    )
    start = end - timedelta(days=price_days)

    countries_added = _seed_countries(db)
    price_rows = _seed_prices(
        db, start, end, use_pipeline_csv, settings.pipeline_prices_csv
    )
    sites_added = _seed_sites(db, sites_per_country)
    grid_added = _seed_grid_assets(db)
    _seed_users(db)
    projects_added = _seed_demo_projects(db)
    _update_opportunity_scores(db)
    db.commit()

    return {
        "countries": countries_added,
        "price_records": price_rows,
        "sites": sites_added,
        "grid_assets": grid_added,
        "projects": projects_added,
    }


def _seed_countries(db: Session) -> int:
    for c in COUNTRY_MASTER:
        db.add(
            Country(
                country_code=c["country_code"],
                country_name=c["country_name"],
                bidding_zone=c["bidding_zone"],
                bidding_zone_eic=c["bidding_zone_eic"],
                currency="EUR",
                market_operator=c["market_operator"],
                main_grid_operators=c["main_grid_operators"],
                regulatory_summary=c["regulatory_summary"],
                centroid=make_point(c["centroid"][1], c["centroid"][0]),
                bbox=c["bbox"],
                data_source_type="estimated",
            )
        )
    return len(COUNTRY_MASTER)


def _seed_prices(
    db: Session,
    start: datetime,
    end: datetime,
    use_pipeline_csv: bool,
    csv_path: str,
) -> int:
    count = 0
    for idx, c in enumerate(COUNTRY_MASTER):
        series = None
        if use_pipeline_csv:
            series = _load_pipeline_prices(csv_path, c["country_code"], start, end)
        if not series:
            series = _synthetic_prices(
                c["base_price"], c["congestion"], start, end, seed=1000 + idx
            )
        source = "ENTSO-E (pipeline)" if use_pipeline_csv and series else "synthetic"
        for ts, price in series:
            db.add(
                PriceRecord(
                    timestamp=ts,
                    country_code=c["country_code"],
                    bidding_zone=c["bidding_zone"],
                    market_type="day_ahead",
                    price_eur_mwh=price,
                    source=source,
                    data_source_type="mock",
                )
            )
            count += 1
        db.flush()
    return count


def _zone_spread(db: Session, country_code: str) -> tuple[float, int, float]:
    """从已 seed 的电价估算日均价差、负电价小时与波动率，供评分用。"""
    rows = db.scalars(
        select(PriceRecord.price_eur_mwh).where(
            PriceRecord.country_code == country_code
        )
    ).all()
    if not rows:
        return 100.0, 0, 50.0
    mean = sum(rows) / len(rows)
    mx, mn = max(rows), min(rows)
    neg = sum(1 for p in rows if p <= 0)
    var = sum((p - mean) ** 2 for p in rows) / len(rows)
    std = math.sqrt(var)
    vol = (std / abs(mean) * 100.0) if mean else 0.0
    return round(mx - mn, 2), neg, round(vol, 2)


def _seed_sites(db: Session, per_country: int) -> int:
    count = 0
    for c in COUNTRY_MASTER:
        spread, neg_hours, vol = _zone_spread(db, c["country_code"])
        regions = _REGION_NAMES[c["country_code"]]
        for i in range(per_country):
            rng = random.Random(hash((c["country_code"], i)) & 0xFFFFFFFF)
            west, south, east, north = c["bbox"]
            lat = round(rng.uniform(south, north), 5)
            lng = round(rng.uniform(west, east), 5)
            land_use = _LAND_USES[i % len(_LAND_USES)]
            area_m2 = round(rng.uniform(15000, 120000), 0)
            dist = round(rng.uniform(0.4, 18.0), 2)
            voltage = rng.choice([50, 110, 150, 220, 380])
            avail = round(rng.uniform(10, 220), 1)

            inp = ScoreInputs(
                country_code=c["country_code"],
                average_daily_spread_eur_mwh=spread,
                negative_price_hours=neg_hours,
                high_price_hours=int(neg_hours * 0.7),
                volatility_index=vol,
                nearest_substation_distance_km=dist,
                possible_voltage_kv=voltage,
                area_m2=area_m2,
                land_use=land_use,
                environmental_restriction=(rng.random() < 0.15),
                community_sentiment_index=round(rng.uniform(0.45, 0.8), 2),
                permitting_months=_PERMITTING_MONTHS.get(c["country_code"], 12.0),
                grid_available_capacity_mw=avail,
                grid_congestion=c["congestion"],
            )
            scores = compute_scores(inp)
            total = scores["total_score"]

            power = round(min(avail, area_m2 / 10000 * 8.0, 150.0), 1)
            duration = rng.choice([2.0, 4.0])
            capacity = round(power * duration, 1)
            fin = calculate(
                RevenueInput(
                    country_code=c["country_code"],
                    power_mw=power or 10.0,
                    capacity_mwh=capacity or 20.0,
                )
            )

            site_id = f"{c['country_code']}-SITE-{i + 1:03d}"
            db.add(
                CandidateSite(
                    site_id=site_id,
                    site_name=f"{regions[i % len(regions)]} BESS Site {i + 1}",
                    country_code=c["country_code"],
                    latitude=lat,
                    longitude=lng,
                    geom=make_point(lng, lat),
                    area_m2=area_m2,
                    land_use=land_use,
                    estimated_power_mw=power,
                    estimated_capacity_mwh=capacity,
                    nearest_substation_distance_km=dist,
                    possible_voltage_kv=voltage,
                    nearest_substation={
                        "asset_id": f"{c['country_code']}-SUB-{i + 1:03d}",
                        "name": f"Mock {voltage}kV Substation",
                        "distance_km": dist,
                        "voltage_kv": voltage,
                    },
                    scores=scores,
                    total_score=total,
                    score_class=score_to_class(total),
                    estimated_project_irr=fin["project_irr"],
                    risk_level=risk_from_score(total),
                    risk_summary={
                        "grid_risk": risk_from_score(scores["grid_connection_score"]),
                        "land_risk": risk_from_score(scores["land_suitability_score"]),
                        "permitting_risk": risk_from_score(
                            scores["permitting_risk_score"]
                        ),
                        "community_risk": risk_from_score(
                            scores["community_sentiment_score"]
                        ),
                        "environmental_risk": risk_from_score(
                            scores["environmental_constraint_score"]
                        ),
                        "revenue_risk": risk_from_score(
                            scores["market_revenue_score"]
                        ),
                    },
                    red_flags=_red_flags(scores, inp),
                    recommended_next_actions=[
                        "Contact DSO for grid pre-check",
                        "Verify land ownership",
                        "Run detailed revenue backtest",
                    ],
                    data_source_type="mock",
                )
            )
            count += 1
        db.flush()
    return count


def _red_flags(scores: dict, inp: ScoreInputs) -> list[str]:
    flags: list[str] = []
    if scores["grid_connection_score"] < 60:
        flags.append("Grid capacity not confirmed")
    if inp.environmental_restriction:
        flags.append("Environmental restriction present")
    flags.append("Community sentiment data is estimated")
    return flags


def _seed_grid_assets(db: Session) -> int:
    sites = db.scalars(select(CandidateSite)).all()
    count = 0
    for s in sites:
        sub = s.nearest_substation or {}
        db.add(
            GridAsset(
                asset_id=sub.get("asset_id", f"{s.site_id}-SUB"),
                asset_type="substation",
                name=sub.get("name", "Mock Substation"),
                country_code=s.country_code,
                voltage_kv=sub.get("voltage_kv", s.possible_voltage_kv),
                operator="Unknown",
                latitude=s.latitude,
                longitude=s.longitude,
                geom=make_point(s.longitude, s.latitude),
                source="OpenStreetMap",
                data_source_type="estimated",
                data_quality="partial",
            )
        )
        count += 1
    return count


def _seed_users(db: Session) -> None:
    db.add_all(
        [
            User(
                user_id="user_demo",
                email="demo@bessatlas.eu",
                name="Demo User",
                role="pro",
                organization_id="org_demo",
            ),
            User(
                user_id="user_admin",
                email="admin@bessatlas.eu",
                name="Admin User",
                role="admin",
                organization_id="org_demo",
            ),
        ]
    )


def _seed_demo_projects(db: Session) -> int:
    """为 demo 组织挂几个高分地块到 pipeline，便于受保护端点演示。"""
    top_sites = db.scalars(
        select(CandidateSite).order_by(CandidateSite.total_score.desc()).limit(3)
    ).all()
    stages = ["Screening", "Grid Pre-check", "Permitting"]
    for i, s in enumerate(top_sites):
        db.add(
            PipelineProject(
                project_id=f"proj_{i + 1:03d}",
                site_id=s.site_id,
                project_name=f"{s.site_name} Project",
                country_code=s.country_code,
                power_mw=s.estimated_power_mw,
                capacity_mwh=s.estimated_capacity_mwh,
                stage=stages[i % len(stages)],
                total_score=s.total_score,
                estimated_irr=s.estimated_project_irr,
                risk_level=s.risk_level,
                owner_user_id="user_demo",
                organization_id="org_demo",
                next_action="Contact DSO for grid pre-check",
            )
        )
    return len(top_sites)


def _update_opportunity_scores(db: Session) -> None:
    """国家机会分 = 该国地块综合分均值。"""
    for c in db.scalars(select(Country)).all():
        avg = db.scalar(
            select(func.avg(CandidateSite.total_score)).where(
                CandidateSite.country_code == c.country_code
            )
        )
        if avg is not None:
            c.opportunity_score = round(float(avg), 2)
            c.score_class = score_to_class(c.opportunity_score)
