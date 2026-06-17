"""健康检查与认证测试。"""

from __future__ import annotations

import jwt


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["data"]["status"] == "ok"
    assert body["data"]["service"]


def test_me_requires_auth(client):
    r = client.get("/api/me")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "UNAUTHORIZED"


def test_me_with_dev_token(client, user_headers):
    r = client.get("/api/me", headers=user_headers)
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["role"] == "pro"
    assert data["email"]


def test_me_with_admin_token(client, admin_headers):
    r = client.get("/api/me", headers=admin_headers)
    assert r.json()["data"]["role"] == "admin"


def test_me_with_real_jwt(client, settings):
    """用 Supabase secret 签发的真实 JWT 应被接受。"""
    token = jwt.encode(
        {
            "sub": "user_jwt",
            "email": "jwt@bessatlas.eu",
            "role": "pro",
            "organization_id": "org_jwt",
        },
        settings.supabase_jwt_secret,
        algorithm="HS256",
    )
    r = client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["data"]["user_id"] == "user_jwt"


def test_invalid_token_rejected(client):
    r = client.get("/api/me", headers={"Authorization": "Bearer garbage"})
    assert r.status_code == 401
