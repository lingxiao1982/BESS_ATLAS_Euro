"""项目 pipeline CRUD 测试（受保护 + 组织隔离）。"""

from __future__ import annotations


def test_pipeline_requires_auth(client):
    assert client.get("/api/pipeline/projects").status_code == 401


def test_list_seeded_projects(client, user_headers):
    r = client.get("/api/pipeline/projects", headers=user_headers)
    assert r.status_code == 200
    # seed 了 3 个 demo 项目（同组织可见）
    assert len(r.json()["data"]) >= 3


def test_create_get_update_delete(client, user_headers):
    # 取一个站址挂到 pipeline
    site = client.get("/api/sites", params={"page_size": 1}).json()["data"][0]
    create = client.post(
        "/api/pipeline/projects",
        headers=user_headers,
        json={
            "site_id": site["site_id"],
            "project_name": "Test Project",
            "stage": "Screening",
            "due_date": "2026-09-01",
        },
    )
    assert create.status_code == 200
    pid = create.json()["data"]["project_id"]

    # 详情：应继承站址的 country/power
    detail = client.get(f"/api/pipeline/projects/{pid}", headers=user_headers)
    assert detail.status_code == 200
    assert detail.json()["data"]["country_code"] == site["country_code"]

    # 更新阶段
    patch = client.patch(
        f"/api/pipeline/projects/{pid}",
        headers=user_headers,
        json={"stage": "Grid Pre-check", "notes": "moved"},
    )
    assert patch.status_code == 200
    assert client.get(f"/api/pipeline/projects/{pid}", headers=user_headers).json()[
        "data"
    ]["stage"] == "Grid Pre-check"

    # 删除
    assert client.delete(
        f"/api/pipeline/projects/{pid}", headers=user_headers
    ).status_code == 200
    assert client.get(
        f"/api/pipeline/projects/{pid}", headers=user_headers
    ).status_code == 404


def test_create_invalid_stage(client, user_headers):
    r = client.post(
        "/api/pipeline/projects",
        headers=user_headers,
        json={"project_name": "Bad", "stage": "NotAStage"},
    )
    assert r.status_code == 400


def test_create_missing_site(client, user_headers):
    r = client.post(
        "/api/pipeline/projects",
        headers=user_headers,
        json={"site_id": "missing", "project_name": "X", "stage": "Screening"},
    )
    assert r.status_code == 404
