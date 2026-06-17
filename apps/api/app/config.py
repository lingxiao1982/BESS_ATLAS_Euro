"""应用配置（pydantic-settings）。

通过环境变量覆盖；提供开发友好的默认值，保证开箱即用与可测试。
关键变量：
- ``DATABASE_URL``：默认 SQLite 文件库；生产填 PostgreSQL+PostGIS DSN。
- ``SUPABASE_JWT_SECRET``：Supabase JWT (HS256) 校验密钥。
- ``AUTH_DEV_MODE``：开发模式，接受静态调试 token，便于本地/CI。
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_APP_DIR = Path(__file__).resolve().parent
_API_ROOT = _APP_DIR.parent


class Settings(BaseSettings):
    """运行时配置。"""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "bessatlas-api"
    version: str = "1.0.0"
    api_prefix: str = "/api"

    # 数据库：默认 SQLite，生产可替换为 postgresql+psycopg://...
    database_url: str = f"sqlite:///{(_API_ROOT / 'bessatlas.db').as_posix()}"

    # 认证
    supabase_jwt_secret: str = "dev-insecure-secret-change-me-min-32-bytes-长度"
    jwt_algorithms: tuple[str, ...] = ("HS256",)
    jwt_audience: str | None = None
    auth_dev_mode: bool = True  # 生产应设为 False
    dev_user_token: str = "dev-token"  # 开发态：pro 用户
    dev_admin_token: str = "dev-admin-token"  # 开发态：admin 用户

    # CORS（apps/web 本地开发地址）
    cors_origins: tuple[str, ...] = (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    )

    # 数据 seed
    auto_seed: bool = True
    #: data-pipeline 电价 CSV（存在则用真实合成电价，否则内置回退）
    pipeline_prices_csv: str = (
        (_API_ROOT.parent.parent / "packages" / "data-pipeline" / "output" / "mock"
         / "day_ahead_prices.csv").as_posix()
    )
    #: 报告输出目录
    reports_dir: str = (_API_ROOT / "generated_reports").as_posix()


@lru_cache
def get_settings() -> Settings:
    """单例配置。"""
    return Settings()
