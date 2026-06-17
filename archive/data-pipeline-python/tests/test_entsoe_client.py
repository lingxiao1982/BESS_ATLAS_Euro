"""ENTSO-E 客户端单元测试（合成生成、XML 解析、回退）。"""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from bessatlas.entsoe_client import (
    EntsoeClient,
    generate_synthetic_prices,
    parse_dayahead_xml,
)

# 简化的 ENTSO-E 日前电价 XML（带命名空间，2 个小时点）。
_SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Publication_MarketDocument xmlns="urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:0">
  <TimeSeries>
    <Period>
      <timeInterval>
        <start>2025-01-01T00:00Z</start>
        <end>2025-01-01T02:00Z</end>
      </timeInterval>
      <resolution>PT60M</resolution>
      <Point>
        <position>1</position>
        <price.amount>50.5</price.amount>
      </Point>
      <Point>
        <position>2</position>
        <price.amount>61.2</price.amount>
      </Point>
    </Period>
  </TimeSeries>
</Publication_MarketDocument>
"""


def test_parse_dayahead_xml():
    """应解析出 2 个逐小时点，时间戳与价格正确。"""
    df = parse_dayahead_xml(_SAMPLE_XML)
    assert list(df.columns) == ["timestamp", "price_eur_mwh"]
    assert len(df) == 2
    assert df.iloc[0]["price_eur_mwh"] == 50.5
    assert df.iloc[1]["price_eur_mwh"] == 61.2
    # 第二点应比第一点晚 1 小时
    delta = df.iloc[1]["timestamp"] - df.iloc[0]["timestamp"]
    assert delta == pd.Timedelta(hours=1)


def test_parse_empty_xml_returns_empty():
    """无 TimeSeries 的 XML 返回空表。"""
    df = parse_dayahead_xml("<root></root>")
    assert df.empty


def test_synthetic_prices_shape_and_determinism():
    """合成电价应为逐小时、确定性（同参数两次结果一致）。"""
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    end = datetime(2025, 1, 4, tzinfo=timezone.utc)
    a = generate_synthetic_prices("DE", start, end)
    b = generate_synthetic_prices("DE", start, end)
    assert len(a) == 72  # 3 天 * 24
    pd.testing.assert_frame_equal(a, b)
    assert {"timestamp", "price_eur_mwh"} == set(a.columns)


def test_client_falls_back_to_synthetic_without_token():
    """无 token 时应回退合成数据，source 标记为 synthetic。"""
    client = EntsoeClient(token=None)
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    end = datetime(2025, 1, 3, tzinfo=timezone.utc)
    result = client.fetch_day_ahead_prices("NL", start, end)
    assert result.source == "synthetic"
    assert not result.prices.empty
    assert result.zone_iso2 == "NL"


def test_client_unknown_country_raises():
    """未知国家代码应抛 KeyError。"""
    client = EntsoeClient(token=None)
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    end = datetime(2025, 1, 2, tzinfo=timezone.utc)
    try:
        client.fetch_day_ahead_prices("FR", start, end)
        assert False, "应抛出 KeyError"
    except KeyError:
        pass
