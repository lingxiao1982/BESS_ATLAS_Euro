"""评分与收益 API + 服务层测试。"""

from __future__ import annotations

from app.services.financial import RevenueInput, calculate, irr, npv
from app.services.scoring import ScoreInputs, compute_scores


# ----------------------------- 服务层（确定性） --------------------------- #
def test_scoring_deterministic_and_bounded():
    inp = ScoreInputs(
        country_code="DE",
        average_daily_spread_eur_mwh=150,
        negative_price_hours=300,
        volatility_index=60,
        nearest_substation_distance_km=2,
        possible_voltage_kv=220,
        area_m2=50000,
        land_use="industrial",
    )
    a = compute_scores(inp)
    b = compute_scores(inp)
    assert a == b
    for k, v in a.items():
        assert 0 <= v <= 100
    # total_score 为加权和
    assert abs(a["total_score"] - sum(
        a[k] * w for k, w in {
            "market_revenue_score": 0.25,
            "grid_connection_score": 0.25,
            "land_suitability_score": 0.15,
            "permitting_risk_score": 0.15,
            "community_sentiment_score": 0.10,
            "environmental_constraint_score": 0.10,
        }.items()
    )) < 0.05


def test_npv_irr_basic():
    cf = [-100.0, 60.0, 60.0, 60.0]
    assert npv(0.0, cf) == 80.0
    rate = irr(cf)
    assert rate is not None and 0.3 < rate < 0.4


def test_financial_calculate_fields():
    res = calculate(
        RevenueInput(country_code="DE", power_mw=50, capacity_mwh=100)
    )
    expected = {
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
    }
    assert expected <= set(res)
    assert res["total_capex_eur"] == 100 * 350000


# ----------------------------- API ---------------------------------------- #
def test_scoring_site_endpoint(client):
    payload = {
        "site_id": "site_x",
        "inputs": {
            "country_code": "DE",
            "average_daily_spread_eur_mwh": 95.4,
            "negative_price_hours": 450,
            "nearest_substation_distance_km": 1.8,
            "possible_voltage_kv": 110,
            "area_m2": 42000,
            "land_use": "industrial",
            "environmental_restriction": False,
            "community_sentiment_index": 0.7,
        },
    }
    r = client.post("/api/scoring/site", json=payload)
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["site_id"] == "site_x"
    assert "weights" in data
    assert abs(sum(data["weights"].values()) - 1.0) < 1e-6
    assert 0 <= data["scores"]["total_score"] <= 100


def test_revenue_calculate_endpoint(client):
    payload = {"country_code": "DE", "power_mw": 50, "capacity_mwh": 100}
    r = client.post("/api/revenue/calculate", json=payload)
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["power_mw"] == 50
    assert data["disclaimer"]


def test_revenue_compare_duration(client):
    payload = {"country_code": "DE", "power_mw": 50, "durations_h": [2, 4]}
    r = client.post("/api/revenue/compare-duration", json=payload)
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data) == 2
    durations = {row["duration_h"] for row in data}
    assert durations == {2, 4}
    # 4h 能量是 2h 的两倍
    by_d = {row["duration_h"]: row for row in data}
    assert by_d[4]["capacity_mwh"] == 2 * by_d[2]["capacity_mwh"]


def test_revenue_validation_error(client):
    # power_mw 必须 > 0
    r = client.post("/api/revenue/calculate", json={"country_code": "DE", "power_mw": 0, "capacity_mwh": 100})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"
