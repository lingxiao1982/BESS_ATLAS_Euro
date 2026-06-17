"""候选地块与电网资产 API 测试。"""

from __future__ import annotations


def test_list_sites(client):
    r = client.get("/api/sites")
    assert r.status_code == 200
    body = r.json()
    assert "meta" in body and "total" in body["meta"]
    assert len(body["data"]) > 0
    # 默认按总分降序
    scores = [s["total_score"] for s in body["data"]]
    assert scores == sorted(scores, reverse=True)


def test_list_sites_filter_country_and_score(client):
    r = client.get("/api/sites", params={"country_code": "DE", "min_score": 0})
    data = r.json()["data"]
    assert all(s["country_code"] == "DE" for s in data)


def test_list_sites_pagination(client):
    r = client.get("/api/sites", params={"page": 1, "page_size": 2})
    body = r.json()
    assert len(body["data"]) <= 2
    assert body["meta"]["page_size"] == 2


def test_site_detail(client):
    listed = client.get("/api/sites", params={"page_size": 1}).json()["data"]
    site_id = listed[0]["site_id"]
    r = client.get(f"/api/sites/{site_id}")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["site_id"] == site_id
    assert "geometry" in data
    assert "scores" in data
    assert "total_score" in data["scores"]
    assert "risk_summary" in data


def test_site_not_found(client):
    assert client.get("/api/sites/nope").status_code == 404


def test_evaluate_site(client):
    payload = {
        "country_code": "DE",
        "latitude": 52.0,
        "longitude": 10.0,
        "area_m2": 40000,
        "land_use": "industrial",
        "target_power_mw": 50,
        "target_capacity_mwh": 100,
    }
    r = client.post("/api/sites/evaluate", json=payload)
    assert r.status_code == 200
    data = r.json()["data"]
    scores = data["scores"]
    assert 0 <= scores["total_score"] <= 100
    assert data["score_class"] in {"A", "B", "C", "D", "E"}


def test_grid_assets(client):
    r = client.get("/api/grid-assets", params={"country_code": "DE"})
    assert r.status_code == 200
    data = r.json()["data"]
    assert all(a["country_code"] == "DE" for a in data)
    if data:
        assert data[0]["geometry"]["type"] == "Point"
