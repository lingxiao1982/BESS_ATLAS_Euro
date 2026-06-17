"""电价 API 测试。"""

from __future__ import annotations


def test_day_ahead_requires_params(client):
    # 缺 bidding_zone 应 422
    r = client.get("/api/prices/day-ahead", params={"from": "2026-01-01", "to": "2026-02-01"})
    assert r.status_code == 422


def test_day_ahead_returns_series(client):
    r = client.get(
        "/api/prices/day-ahead",
        params={
            "bidding_zone": "DE-LU",
            "from": "2026-05-01",
            "to": "2026-05-03",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["meta"]["count"] == len(body["data"])
    if body["data"]:
        row = body["data"][0]
        assert row["bidding_zone"] == "DE-LU"
        assert "price_eur_mwh" in row
        assert "data_source_type" in row


def test_day_ahead_invalid_range(client):
    r = client.get(
        "/api/prices/day-ahead",
        params={"bidding_zone": "DE-LU", "from": "2026-05-05", "to": "2026-05-01"},
    )
    assert r.status_code == 400


def test_analytics_monthly(client):
    r = client.get(
        "/api/prices/analytics",
        params={
            "bidding_zone": "DE-LU",
            "from": "2026-04-01",
            "to": "2026-06-01",
            "group_by": "monthly",
        },
    )
    assert r.status_code == 200
    data = r.json()["data"]
    if data:
        row = data[0]
        assert {"period", "average_price_eur_mwh", "volatility_index"} <= set(row)


def test_analytics_invalid_group_by(client):
    r = client.get(
        "/api/prices/analytics",
        params={"bidding_zone": "DE-LU", "from": "2026-04-01", "to": "2026-05-01", "group_by": "weekly"},
    )
    assert r.status_code == 400


def test_price_import_requires_admin(client, user_headers, admin_headers):
    payload = {
        "source": "ENTSO-E",
        "bidding_zone": "DE-LU",
        "from_date": "2025-01-01",
        "to_date": "2025-12-31",
    }
    # 无 token
    assert client.post("/api/prices/import", json=payload).status_code == 401
    # pro 用户被拒
    assert client.post("/api/prices/import", json=payload, headers=user_headers).status_code == 403
    # admin 通过
    r = client.post("/api/prices/import", json=payload, headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "queued"
