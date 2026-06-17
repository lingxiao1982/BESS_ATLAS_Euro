"""认证与授权。

支持两种 bearer token：
1. **Supabase / JWT (HS256)**：用 ``SUPABASE_JWT_SECRET`` 校验，
   从 claims 解析 ``sub`` / ``email`` / ``role`` / ``organization_id``。
2. **开发态静态 token**（``AUTH_DEV_MODE=True`` 时）：``dev-token`` → pro 用户，
   ``dev-admin-token`` → admin，便于本地与 CI，无需签发 JWT。

依赖：
- :func:`get_current_user` 必须登录；
- :func:`get_optional_user` 可选登录（公开端点）；
- :func:`require_admin` 需要 admin 角色。
"""

from __future__ import annotations

from dataclasses import dataclass

import jwt
from fastapi import Depends, Request

from .common import forbidden, unauthorized
from .config import Settings, get_settings


@dataclass
class CurrentUser:
    """当前请求的认证主体。"""

    user_id: str
    email: str
    name: str
    role: str  # free | pro | admin
    organization_id: str | None


# 开发态静态 token → 用户映射。
_DEV_USERS: dict[str, CurrentUser] = {}


def _dev_users(settings: Settings) -> dict[str, CurrentUser]:
    global _DEV_USERS
    if not _DEV_USERS:
        _DEV_USERS = {
            settings.dev_user_token: CurrentUser(
                user_id="user_demo",
                email="demo@bessatlas.eu",
                name="Demo User",
                role="pro",
                organization_id="org_demo",
            ),
            settings.dev_admin_token: CurrentUser(
                user_id="user_admin",
                email="admin@bessatlas.eu",
                name="Admin User",
                role="admin",
                organization_id="org_demo",
            ),
        }
    return _DEV_USERS


def _extract_bearer(request: Request) -> str | None:
    header = request.headers.get("Authorization") or request.headers.get(
        "authorization"
    )
    if not header:
        return None
    parts = header.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1].strip()


def _user_from_jwt(token: str, settings: Settings) -> CurrentUser | None:
    """用 Supabase secret 校验 JWT 并构造用户；失败返回 None。"""
    try:
        options = {"verify_aud": settings.jwt_audience is not None}
        claims = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=list(settings.jwt_algorithms),
            audience=settings.jwt_audience,
            options=options,
        )
    except jwt.PyJWTError:
        return None

    user_id = claims.get("sub") or claims.get("user_id")
    if not user_id:
        return None
    # Supabase 角色常见于 app_metadata.role 或自定义 claim。
    role = (
        claims.get("role")
        or (claims.get("app_metadata") or {}).get("role")
        or "free"
    )
    return CurrentUser(
        user_id=str(user_id),
        email=claims.get("email", ""),
        name=claims.get("name", claims.get("email", "User")),
        role=str(role),
        organization_id=claims.get("organization_id")
        or (claims.get("app_metadata") or {}).get("organization_id"),
    )


def _resolve_user(request: Request, settings: Settings) -> CurrentUser | None:
    token = _extract_bearer(request)
    if not token:
        return None
    if settings.auth_dev_mode:
        dev = _dev_users(settings).get(token)
        if dev is not None:
            return dev
    return _user_from_jwt(token, settings)


def get_optional_user(
    request: Request, settings: Settings = Depends(get_settings)
) -> CurrentUser | None:
    """可选认证：未携带/无效 token 返回 None（公开端点用）。"""
    return _resolve_user(request, settings)


def get_current_user(
    request: Request, settings: Settings = Depends(get_settings)
) -> CurrentUser:
    """必须认证：失败抛 401。"""
    user = _resolve_user(request, settings)
    if user is None:
        raise unauthorized()
    return user


def require_admin(
    user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """需要 admin 角色：否则抛 403。"""
    if user.role != "admin":
        raise forbidden("Admin role required")
    return user
