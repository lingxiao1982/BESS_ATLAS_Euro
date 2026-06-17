"""数据管道编排入口。

端到端流程：
1. 对 DE/NL/BE/AT 逐个竞价区拉取日前电价（真实或合成）；
2. 计算逐小时/日/月价格指标与竞价区汇总；
3. 计算 Market Revenue Score 与六维选址评分、综合适宜度；
4. 生成 mock 地块/项目/国家汇总与 2h/4h 收益模型；
5. 输出 CSV / Parquet（表格）与 JSON（API 形状）。

命令行用法::

    python -m bessatlas.generate --output ./output --days 365 --parcels 12
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .config import TARGET_ISO2
from .entsoe_client import EntsoeClient
from .io_utils import strip_internal_keys, write_json, write_table
from .mock_data import (
    build_country_summary,
    build_zone_market_context,
    generate_parcels,
    generate_projects,
)
from .price_metrics import (
    compute_daily_metrics,
    compute_monthly_metrics,
    summarize_zone_metrics,
)
from .revenue_model import compare_durations

logger = logging.getLogger(__name__)


def _flatten_scores(record: dict) -> dict:
    """将嵌套 ``scores`` 与 ``centroid`` 展平为表格列。"""
    flat = strip_internal_keys(record).copy()
    scores = flat.pop("scores", {})
    for k, v in scores.items():
        flat[f"score_{k}"] = v
    centroid = flat.pop("centroid", {})
    flat["centroid_lat"] = centroid.get("lat")
    flat["centroid_lng"] = centroid.get("lng")
    # 列表字段转为分号分隔字符串，便于 CSV。
    for key, value in list(flat.items()):
        if isinstance(value, list):
            flat[key] = ";".join(map(str, value))
    return flat


def run_pipeline(
    output_dir: Path,
    days: int = 365,
    parcels_per_country: int = 12,
    reference_date: datetime | None = None,
    token: str | None = None,
    allow_synthetic_fallback: bool = True,
) -> dict:
    """执行完整管道并写出所有输出。

    Args:
        output_dir: 输出根目录。
        days: 回溯天数（电价区间长度）。
        parcels_per_country: 每国生成地块数。
        reference_date: 区间结束日（默认当前 UTC）。
        token: ENTSO-E token（None 时尝试环境变量，再回退合成）。
        allow_synthetic_fallback: API 失败是否回退合成。

    Returns:
        manifest dict（含各输出文件路径与汇总统计）。
    """
    output_dir = Path(output_dir)
    end = reference_date or datetime.now(timezone.utc)
    end = end.replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(days=days)

    client = EntsoeClient(
        token=token, allow_synthetic_fallback=allow_synthetic_fallback
    )

    all_prices: list[pd.DataFrame] = []
    all_daily: list[pd.DataFrame] = []
    all_monthly: list[pd.DataFrame] = []
    zone_summaries: list[dict] = []
    parcels_records: list[dict] = []
    projects_records: list[dict] = []
    countries_records: list[dict] = []
    revenue_records: list[dict] = []
    sources: dict[str, str] = {}

    for iso2 in TARGET_ISO2:
        logger.info("处理竞价区 %s ...", iso2)
        result = client.fetch_day_ahead_prices(iso2, start, end)
        sources[iso2] = result.source

        prices = result.prices.copy()
        prices.insert(0, "iso2", iso2)
        prices["country_code"] = iso2
        prices["bidding_zone"] = _api_bidding_zone(iso2)
        prices["market_type"] = "day_ahead"
        prices["currency"] = "EUR"
        prices["source"] = "ENTSO-E" if result.source == "entsoe" else "synthetic"
        prices["data_source_type"] = "real" if result.source == "entsoe" else "mock"
        prices["data_quality"] = "complete"
        prices["imported_at"] = datetime.now(timezone.utc).isoformat()
        all_prices.append(prices)

        daily = compute_daily_metrics(result.prices)
        daily.insert(0, "iso2", iso2)
        daily["country_code"] = iso2
        daily["bidding_zone"] = _api_bidding_zone(iso2)
        daily["period"] = daily["date"].astype(str)
        daily["average_price_eur_mwh"] = daily["mean_price"]
        daily["max_price_eur_mwh"] = daily["max_price"]
        daily["min_price_eur_mwh"] = daily["min_price"]
        daily["average_daily_spread_eur_mwh"] = daily["daily_spread"]
        all_daily.append(daily)

        monthly = compute_monthly_metrics(result.prices)
        monthly.insert(0, "iso2", iso2)
        all_monthly.append(monthly)

        metrics = summarize_zone_metrics(result.prices)
        metrics["total_hours"] = int(len(result.prices))
        zone_summary = {"iso2": iso2, "source": result.source, **metrics}
        zone_summaries.append(zone_summary)

        ctx = build_zone_market_context(iso2, metrics)
        parcels = generate_parcels(ctx, count=parcels_per_country)
        projects = generate_projects(ctx, parcels)
        country = build_country_summary(ctx, parcels)

        parcels_records.extend(parcels)
        projects_records.extend(projects)
        countries_records.append(country)

        # 2h vs 4h 收益对比（参考功率 50 MW）。
        comparison = compare_durations(
            power_mw=50.0,
            capture_spread_eur_mwh=ctx.capture_spread,
            ancillary_eur_per_mw_y=ctx.ancillary_eur_per_mw_y,
        )
        for duration, model in comparison.items():
            revenue_records.append(
                {
                    "iso2": iso2,
                    "duration_hours": duration,
                    "power_mw": model.power_mw,
                    "energy_mwh": model.energy_mwh,
                    "capture_spread_eur_mwh": round(ctx.capture_spread, 2),
                    "total_capex_eur": model.total_capex_eur,
                    "annual_revenue_eur": model.annual_revenue_eur,
                    "annual_arbitrage_eur": model.annual_arbitrage_eur,
                    "annual_ancillary_eur": model.annual_ancillary_eur,
                    "annual_opex_eur": model.annual_opex_eur,
                    "npv_eur": model.npv_eur,
                    "irr_percent": model.irr_percent,
                    "payback_years": model.payback_years,
                    "lcoe_eur_mwh": model.lcoe_eur_mwh,
                }
            )

    # ----------------------------- 写出 ----------------------------- #
    manifest: dict = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "countries": list(TARGET_ISO2),
        "price_sources": sources,
        "files": {},
        "summary": {},
    }

    tabular_dir = output_dir / "tabular"
    api_dir = output_dir / "api"

    # 1) 电价与指标
    manifest["files"]["prices_dayahead"] = write_table(
        pd.concat(all_prices, ignore_index=True), tabular_dir, "prices_dayahead"
    )
    manifest["files"]["price_daily_metrics"] = write_table(
        pd.concat(all_daily, ignore_index=True), tabular_dir, "price_daily_metrics"
    )
    manifest["files"]["price_monthly_metrics"] = write_table(
        pd.concat(all_monthly, ignore_index=True),
        tabular_dir,
        "price_monthly_metrics",
    )
    manifest["files"]["zone_metrics_summary"] = write_table(
        pd.DataFrame(zone_summaries), tabular_dir, "zone_metrics_summary"
    )
    manifest["files"]["bess_revenue_model"] = write_table(
        pd.DataFrame(revenue_records), tabular_dir, "bess_revenue_model"
    )

    # 2) 业务对象（表格展平版）
    manifest["files"]["countries"] = write_table(
        pd.DataFrame([_flatten_scores(c) for c in countries_records]),
        tabular_dir,
        "countries",
    )
    manifest["files"]["parcels"] = write_table(
        pd.DataFrame([_flatten_scores(p) for p in parcels_records]),
        tabular_dir,
        "parcels",
    )
    manifest["files"]["projects"] = write_table(
        pd.DataFrame([_flatten_project(p) for p in projects_records]),
        tabular_dir,
        "projects",
    )

    # 3) API 形状 JSON（去内部字段）
    manifest["files"]["countries_json"] = write_json(
        [strip_internal_keys(c) for c in countries_records], api_dir, "countries"
    )
    manifest["files"]["parcels_json"] = write_json(
        [strip_internal_keys(p) for p in parcels_records], api_dir, "parcels"
    )
    manifest["files"]["projects_json"] = write_json(
        [strip_internal_keys(p) for p in projects_records], api_dir, "projects"
    )

    manifest["summary"] = {
        "parcels": len(parcels_records),
        "projects": len(projects_records),
        "price_rows": int(sum(len(p) for p in all_prices)),
        "zone_market_scores": {
            z["iso2"]: round(
                next(
                    c["_marketScore"]
                    for c in countries_records
                    if c["iso2"] == z["iso2"]
                ),
                2,
            )
            for z in zone_summaries
        },
    }

    write_json(manifest, output_dir, "manifest")
    return manifest


def _flatten_project(record: dict) -> dict:
    """项目展平：合并 scores、centroid 与财务快照。"""
    flat = _flatten_scores(record)
    fin = record.get("_financial", {})
    for k, v in fin.items():
        flat[f"fin_{k}"] = v
    return flat


def _api_bidding_zone(iso2: str) -> str:
    """Return the bidding-zone label used by docs/API_SPEC.md examples."""
    return {"DE": "DE-LU", "NL": "NL", "BE": "BE", "AT": "AT"}[iso2]


def main(argv: list[str] | None = None) -> int:
    """命令行入口。"""
    parser = argparse.ArgumentParser(description="BESSAtlas Europe 数据管道")
    parser.add_argument("--output", default="output", help="输出目录")
    parser.add_argument("--days", type=int, default=365, help="电价回溯天数")
    parser.add_argument(
        "--parcels", type=int, default=12, help="每国生成地块数"
    )
    parser.add_argument(
        "--reference-date",
        default=None,
        help="区间结束日 ISO（默认当前 UTC），用于可复现输出",
    )
    parser.add_argument(
        "--no-fallback",
        action="store_true",
        help="禁用合成回退（API 失败则报错）",
    )
    parser.add_argument(
        "--log-level", default="INFO", help="日志级别 (DEBUG/INFO/WARNING)"
    )
    args = parser.parse_args(argv)

    # Windows 控制台默认可能为 cp1252，重配为 UTF-8 以正常输出中文摘要。
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                pass

    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    ref: datetime | None = None
    if args.reference_date:
        ref = datetime.fromisoformat(args.reference_date)
        if ref.tzinfo is None:
            ref = ref.replace(tzinfo=timezone.utc)

    manifest = run_pipeline(
        output_dir=Path(args.output),
        days=args.days,
        parcels_per_country=args.parcels,
        reference_date=ref,
        allow_synthetic_fallback=not args.no_fallback,
    )

    print("数据管道完成。输出汇总：")
    print(f"  期间: {manifest['period']['start']} -> {manifest['period']['end']}")
    print(f"  电价来源: {manifest['price_sources']}")
    print(f"  地块: {manifest['summary']['parcels']}，项目: {manifest['summary']['projects']}")
    print(f"  各国市场评分: {manifest['summary']['zone_market_scores']}")
    print(f"  manifest: {Path(args.output) / 'manifest.json'}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
