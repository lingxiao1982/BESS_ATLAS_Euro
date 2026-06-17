"""Python 引擎与 TS packages/* 引擎的契约一致性测试。"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from app.services.financial import RevenueInput, calculate
from app.services.scoring import ScoreInputs, bess_suitability_score

_REPO_ROOT = Path(__file__).resolve().parents[3]
_FIXTURE = _REPO_ROOT / "tests" / "contract" / "fixtures" / "engines.json"
_RUNNER = _REPO_ROOT / "tests" / "contract" / "run_ts_engines.mjs"


def _run_ts_engines() -> dict:
    """执行 TS 引擎 runner，返回 JSON 结果。"""
    if not (_REPO_ROOT / "packages/scoring-engine/dist/index.js").exists():
        pytest.skip("TS engines not built; run npm run build:scoring && npm run build:revenue")
    proc = subprocess.run(
        ["node", str(_RUNNER), str(_FIXTURE)],
        cwd=str(_REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def _ts_input_to_score_inputs(raw: dict) -> ScoreInputs:
    """TS camelCase → Python ScoreInputs。"""
    return ScoreInputs(
        average_daily_spread_eur_mwh=raw.get("averageDailySpreadEurMwh"),
        negative_price_hours=raw.get("negativePriceHours"),
        high_price_hours=raw.get("highPriceHours"),
        volatility_index=raw.get("volatilityIndex"),
        nearest_substation_distance_km=raw.get("nearestSubstationDistanceKm"),
        possible_voltage_kv=raw.get("possibleVoltageKv"),
        area_m2=raw.get("areaM2"),
        land_use=raw.get("landUse", "mixed"),
        environmental_restriction=raw.get("environmentalRestriction", False),
        community_sentiment_index=raw.get("communitySentimentIndex"),
        permitting_months=raw.get("permittingMonths"),
    )


@pytest.fixture(scope="module")
def ts_output() -> dict:
    return _run_ts_engines()


def test_scoring_matches_ts_engine(ts_output: dict) -> None:
    fixture = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    for raw_inp, ts_result in zip(fixture["scoring"], ts_output["scoring"]):
        py = bess_suitability_score(_ts_input_to_score_inputs(raw_inp))
        assert py["scores"] == ts_result["scores"]
        assert py["data_quality"] == ts_result["data_quality"]


def test_revenue_matches_ts_engine(ts_output: dict) -> None:
    fixture = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    for raw_inp, ts_result in zip(fixture["revenue"], ts_output["revenue"]):
        py = calculate(RevenueInput(**raw_inp))
        for key in (
            "power_mw",
            "capacity_mwh",
            "total_capex_eur",
            "annual_revenue_eur",
            "annual_opex_eur",
            "ebitda_eur",
            "npv_eur",
            "project_irr",
            "equity_irr",
            "payback_years",
            "simplified_dscr",
            "disclaimer",
        ):
            assert py[key] == ts_result[key], key
