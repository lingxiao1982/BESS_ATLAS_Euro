"""国家 API 测试。"""

from __future__ import annotations


def test_list_countries(client):
    r = client.get("/api/countries")
    assert r.status_code == 200
    data = r.json()["data"]
    codes = {c["country_code"] for c in data}
    assert codes == {"DE", "NL", "BE", "AT"}
    # 默认不含 metrics
    assert "opportunity_score" not in data[0]


def test_list_countries_with_metrics(client):
    r = client.get("/api/countries", params={"include_metrics": True})
    data = r.json()["data"]
    assert all("opportunity_score" in c for c in data)
    assert all(c["score_class"] in {"A", "B", "C", "D", "E"} for c in data)


def test_country_detail(client):
    r = client.get("/api/countries/DE")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["country_code"] == "DE"
    assert data["bidding_zone"] == "DE-LU"
    assert isinstance(data["main_grid_operators"], list)


def test_country_detail_case_insensitive(client):
    assert client.get("/api/countries/de").status_code == 200


def test_country_not_found(client):
    r = client.get("/api/countries/FR")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"


def test_country_market_summary(client):
    r = client.get("/api/countries/DE/market-summary")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["country_code"] == "DE"
    assert "average_price_eur_mwh" in data
    assert "estimated_2h_revenue_eur_mw_year" in data
    assert data["estimated_4h_revenue_eur_mw_year"] > 0
