"""pytest 共享夹具与路径配置。"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

# 确保 src 在 sys.path（兼容直接 `pytest` 调用而未安装包的情形）。
_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


@pytest.fixture
def sample_prices() -> pd.DataFrame:
    """构造 3 天逐小时电价，含已知的负电价与高电价点，便于断言。

    设计：
    - 基线 80 EUR/MWh；
    - 每天第 13 小时设为 -10（负电价窗口）；
    - 每天第 19 小时设为 200（高电价窗口）。
    """
    index = pd.date_range(
        "2025-01-01", periods=72, freq="h", tz="UTC"
    )
    prices = []
    for ts in index:
        if ts.hour == 13:
            prices.append(-10.0)
        elif ts.hour == 19:
            prices.append(200.0)
        else:
            prices.append(80.0)
    return pd.DataFrame({"timestamp": index, "price_eur_mwh": prices})


@pytest.fixture
def utc_range() -> tuple[datetime, datetime]:
    """一周的 UTC 区间。"""
    start = datetime(2025, 3, 1, tzinfo=timezone.utc)
    end = datetime(2025, 3, 8, tzinfo=timezone.utc)
    return start, end
