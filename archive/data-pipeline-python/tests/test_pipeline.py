"""mock 数据生成与端到端管道集成测试。"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from bessatlas.generate import run_pipeline
from bessatlas.mock_data import (
    build_zone_market_context,
    generate_parcels,
    generate_projects,
)

# ParcelSummary 必填字段（来自 docs/API_SPEC.md）。
_PARCEL_REQUIRED = {
    "id",
    "name",
    "countryIso2",
    "region",
    "centroid",
    "areaHa",
    "landUse",
    "scores",
    "nearestSubstationKm",
    "substationVoltageKv",
    "gridOperator",
    "status",
    "estimatedPowerMw",
    "estimatedEnergyMwh",
}

_SCORE_KEYS = {"grid", "land", "regulatory", "market", "environmental", "overall"}


def _ctx(iso2: str = "DE"):
    metrics = {
        "mean_price": 85.0,
        "avg_daily_spread": 120.0,
        "avg_monthly_spread": 118.0,
        "negative_price_hours": 60,
        "high_price_hours": 400,
        "volatility_index": 45.0,
        "capture_spread": 70.0,
        "total_hours": 8760,
    }
    return build_zone_market_context(iso2, metrics)


def test_parcels_conform_to_contract():
    """生成的地块应包含 API_SPEC 全部必填字段，评分在 0–100。"""
    parcels = generate_parcels(_ctx(), count=10)
    assert len(parcels) == 10
    for p in parcels:
        assert _PARCEL_REQUIRED <= set(p)
        assert set(p["scores"]) == _SCORE_KEYS
        for v in p["scores"].values():
            assert 0 <= v <= 100
        assert p["landUse"] in {
            "industrial",
            "agricultural",
            "brownfield",
            "mixed",
        }
        assert p["status"] in {
            "candidate",
            "screening",
            "due_diligence",
            "rejected",
        }


def test_parcels_are_deterministic():
    """相同上下文两次生成结果应一致（确定性）。"""
    a = generate_parcels(_ctx(), count=6)
    b = generate_parcels(_ctx(), count=6)
    assert [x["scores"]["overall"] for x in a] == [
        y["scores"]["overall"] for y in b
    ]


def test_projects_link_to_parcels():
    """项目应链接到已存在地块，且数量受限。"""
    ctx = _ctx()
    parcels = generate_parcels(ctx, count=10)
    projects = generate_projects(ctx, parcels, max_projects=4)
    assert len(projects) == 4
    parcel_ids = {p["id"] for p in parcels}
    for proj in projects:
        assert proj["parcelId"] in parcel_ids
        assert proj["_financial"]["capexEur"] > 0


def test_run_pipeline_writes_outputs(tmp_path):
    """端到端管道应生成所有预期文件，JSON 形状符合契约。"""
    manifest = run_pipeline(
        output_dir=tmp_path,
        days=30,
        parcels_per_country=5,
        reference_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )

    # manifest 关键字段
    assert manifest["summary"]["parcels"] == 5 * 4  # 4 国 * 5 地块
    assert set(manifest["price_sources"]) == {"DE", "NL", "BE", "AT"}

    # 文件落盘
    assert (tmp_path / "manifest.json").exists()
    assert (tmp_path / "tabular" / "parcels.csv").exists()
    assert (tmp_path / "tabular" / "parcels.parquet").exists()
    assert (tmp_path / "tabular" / "prices_dayahead.parquet").exists()
    assert (tmp_path / "tabular" / "bess_revenue_model.csv").exists()
    assert (tmp_path / "api" / "parcels.json").exists()

    # API JSON 不应泄露内部下划线字段
    with (tmp_path / "api" / "parcels.json").open(encoding="utf-8") as fh:
        parcels = json.load(fh)
    assert len(parcels) == 20
    assert all(not k.startswith("_") for k in parcels[0])
    assert set(parcels[0]["scores"]) == _SCORE_KEYS


def test_pipeline_reproducible(tmp_path):
    """固定 reference_date 时市场评分应可复现。"""
    m1 = run_pipeline(tmp_path / "a", days=30, parcels_per_country=3,
                      reference_date=datetime(2026, 1, 1, tzinfo=timezone.utc))
    m2 = run_pipeline(tmp_path / "b", days=30, parcels_per_country=3,
                      reference_date=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert m1["summary"]["zone_market_scores"] == m2["summary"]["zone_market_scores"]
