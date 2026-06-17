"""pytest 夹具：临时 SQLite 库 + 已 seed 的 TestClient。

为隔离与可复现，在导入应用前设置环境变量指向临时库，关闭自动 seed，
然后显式建表并 seed 一份小数据集。
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

# 必须在导入 app.* 之前设置环境变量。
_TMP_DIR = tempfile.mkdtemp(prefix="bessatlas_test_")
_DB_PATH = Path(_TMP_DIR) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_DB_PATH.as_posix()}"
os.environ["AUTO_SEED"] = "false"
os.environ["AUTH_DEV_MODE"] = "true"
os.environ["REPORTS_DIR"] = str(Path(_TMP_DIR) / "reports")

from fastapi.testclient import TestClient  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db_migrate import run_migrations  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.seed import seed_all  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _setup_db() -> None:
    """建表并 seed 小数据集（整个测试会话共享）。"""
    run_migrations()
    db = SessionLocal()
    try:
        seed_all(db, sites_per_country=6, price_days=40)
    finally:
        db.close()


@pytest.fixture(scope="session")
def client() -> TestClient:
    """不触发 startup seed 的 TestClient（库已在 _setup_db 中 seed）。"""
    app = create_app()
    # 覆盖 startup：避免重复 seed/建表副作用。
    app.router.on_startup.clear()
    return TestClient(app)


@pytest.fixture(scope="session")
def settings():
    return get_settings()


@pytest.fixture
def user_headers(settings) -> dict:
    """pro 用户鉴权头（开发态静态 token）。"""
    return {"Authorization": f"Bearer {settings.dev_user_token}"}


@pytest.fixture
def admin_headers(settings) -> dict:
    """admin 用户鉴权头。"""
    return {"Authorization": f"Bearer {settings.dev_admin_token}"}
