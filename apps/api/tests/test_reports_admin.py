"""报告导出与管理 API 测试。"""

from __future__ import annotations

import pytest


@pytest.fixture
def a_site_id(client) -> str:
    return client.get("/api/sites", params={"page_size": 1}).json()["data"][0][
        "site_id"
    ]


def test_report_requires_auth(client, a_site_id):
    r = client.post(
        "/api/reports/site-screening",
        json={"site_id": a_site_id, "format": "markdown"},
    )
    assert r.status_code == 401


def test_markdown_report_roundtrip(client, user_headers, a_site_id):
    gen = client.post(
        "/api/reports/site-screening",
        headers=user_headers,
        json={"site_id": a_site_id, "format": "markdown", "include_financials": True},
    )
    assert gen.status_code == 200
    report_id = gen.json()["data"]["report_id"]

    dl = client.get(
        f"/api/reports/{report_id}/download", headers=user_headers
    )
    assert dl.status_code == 200
    assert "BESS Site Screening Report" in dl.text
    assert "Disclaimer" in dl.text or "Indicative Financials" in dl.text


def test_pdf_report(client, user_headers, a_site_id):
    gen = client.post(
        "/api/reports/site-screening",
        headers=user_headers,
        json={"site_id": a_site_id, "format": "pdf"},
    )
    assert gen.status_code == 200
    report_id = gen.json()["data"]["report_id"]
    dl = client.get(f"/api/reports/{report_id}/download", headers=user_headers)
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"
    assert dl.content[:4] == b"%PDF"


def test_docx_report(client, user_headers, a_site_id):
    gen = client.post(
        "/api/reports/site-screening",
        headers=user_headers,
        json={"site_id": a_site_id, "format": "docx"},
    )
    assert gen.status_code == 200
    report_id = gen.json()["data"]["report_id"]
    dl = client.get(f"/api/reports/{report_id}/download", headers=user_headers)
    assert dl.status_code == 200
    # docx 是 zip 容器
    assert dl.content[:2] == b"PK"


def test_report_unsupported_format(client, user_headers, a_site_id):
    r = client.post(
        "/api/reports/site-screening",
        headers=user_headers,
        json={"site_id": a_site_id, "format": "xls"},
    )
    assert r.status_code == 400


def test_admin_data_status(client, admin_headers, user_headers):
    assert client.get("/api/admin/data-status").status_code == 401
    assert client.get("/api/admin/data-status", headers=user_headers).status_code == 403
    r = client.get("/api/admin/data-status", headers=admin_headers)
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["candidate_site_count"] > 0
    assert data["price_record_count"] > 0


def test_admin_data_refresh(client, admin_headers):
    r = client.post(
        "/api/admin/data-refresh",
        headers=admin_headers,
        json={"job_type": "price_import", "country_code": "DE"},
    )
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "queued"
