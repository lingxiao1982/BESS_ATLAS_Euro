"""ENTSO-E 日前电价（Day-ahead Prices, A44）拉取模块。

设计目标：
1. 在配置了 ENTSO-E security token 且网络可用时，调用官方 Restful API
   并解析 XML（``Publication_MarketDocument``）得到逐小时电价；
2. 在无 token / 网络失败 / 解析失败时，回退到“确定性合成生成器”，
   保证下游管道在离线环境中仍可产出结构一致的 mock 数据。

这样前端与后端的联调不依赖外部凭证，同时保留接入真实数据的能力。
"""

from __future__ import annotations

import logging
import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests

from .config import (
    COUNTRIES,
    ENTSOE_BASE_URL,
    ENTSOE_DAYAHEAD_DOCUMENT_TYPE,
    ENTSOE_TOKEN_ENV,
)

logger = logging.getLogger(__name__)

#: ENTSO-E API 时间戳格式：yyyyMMddHHmm（UTC）
_ENTSOE_TS_FMT = "%Y%m%d%H%M"


@dataclass
class PriceFetchResult:
    """单个竞价区的拉取结果。

    Attributes:
        zone_iso2: 国家 ISO2 代码。
        prices: 含 ``timestamp``（UTC, tz-aware）与 ``price_eur_mwh`` 两列的
            逐小时 DataFrame，按时间升序。
        source: ``"entsoe"`` 表示真实 API，``"synthetic"`` 表示回退合成。
    """

    zone_iso2: str
    prices: pd.DataFrame
    source: str


class EntsoeClient:
    """ENTSO-E 日前电价客户端。

    Args:
        token: API security token；为 ``None`` 时尝试从环境变量读取，
            仍为空则全部走合成回退。
        session: 可注入的 ``requests.Session``（便于测试 mock）。
        timeout: 单次 HTTP 超时（秒）。
        allow_synthetic_fallback: API 失败时是否允许回退到合成数据。
    """

    def __init__(
        self,
        token: str | None = None,
        session: requests.Session | None = None,
        timeout: float = 30.0,
        allow_synthetic_fallback: bool = True,
    ) -> None:
        self.token = token or os.environ.get(ENTSOE_TOKEN_ENV)
        self.session = session or requests.Session()
        self.timeout = timeout
        self.allow_synthetic_fallback = allow_synthetic_fallback

    # ------------------------------------------------------------------ #
    # 公共 API
    # ------------------------------------------------------------------ #
    def fetch_day_ahead_prices(
        self,
        iso2: str,
        start: datetime,
        end: datetime,
    ) -> PriceFetchResult:
        """拉取指定国家在 ``[start, end)`` 区间的逐小时日前电价。

        Args:
            iso2: 目标国家 ISO2（必须在 :data:`config.COUNTRIES` 中）。
            start: 起始时间（含），naive 视为 UTC。
            end: 结束时间（不含），naive 视为 UTC。

        Returns:
            :class:`PriceFetchResult`。

        Raises:
            KeyError: 当 ``iso2`` 不是受支持的目标国家。
            RuntimeError: 当 API 失败且禁用合成回退。
        """
        if iso2 not in COUNTRIES:
            raise KeyError(f"不支持的国家代码: {iso2}")

        start_utc = _ensure_utc(start)
        end_utc = _ensure_utc(end)

        if self.token:
            try:
                df = self._request_and_parse(iso2, start_utc, end_utc)
                if not df.empty:
                    return PriceFetchResult(iso2, df, source="entsoe")
                logger.warning("ENTSO-E 返回空数据 (%s)，回退合成。", iso2)
            except Exception as exc:  # noqa: BLE001 - 任意失败都应可回退
                logger.warning("ENTSO-E 拉取失败 (%s): %s，回退合成。", iso2, exc)
        else:
            logger.info("未配置 %s，使用合成日前电价 (%s)。", ENTSOE_TOKEN_ENV, iso2)

        if not self.allow_synthetic_fallback:
            raise RuntimeError(f"ENTSO-E 拉取失败且禁用合成回退: {iso2}")

        df = generate_synthetic_prices(iso2, start_utc, end_utc)
        return PriceFetchResult(iso2, df, source="synthetic")

    # ------------------------------------------------------------------ #
    # 内部：真实 API 调用与解析
    # ------------------------------------------------------------------ #
    def _request_and_parse(
        self, iso2: str, start_utc: datetime, end_utc: datetime
    ) -> pd.DataFrame:
        eic = COUNTRIES[iso2].bidding_zone_eic
        params = {
            "securityToken": self.token,
            "documentType": ENTSOE_DAYAHEAD_DOCUMENT_TYPE,
            "in_Domain": eic,
            "out_Domain": eic,
            "periodStart": start_utc.strftime(_ENTSOE_TS_FMT),
            "periodEnd": end_utc.strftime(_ENTSOE_TS_FMT),
        }
        resp = self.session.get(ENTSOE_BASE_URL, params=params, timeout=self.timeout)
        resp.raise_for_status()
        return parse_dayahead_xml(resp.content)


def parse_dayahead_xml(xml_bytes: bytes | str) -> pd.DataFrame:
    """解析 ENTSO-E ``Publication_MarketDocument`` 日前电价 XML。

    ENTSO-E XML 使用带命名空间的 ``TimeSeries/Period/Point`` 结构，
    每个 ``Period`` 有起始时间与分辨率（一般 PT60M），``Point`` 含
    1-based 的 ``position`` 与 ``price.amount``。

    Args:
        xml_bytes: 原始 XML 字节或字符串。

    Returns:
        含 ``timestamp``（UTC tz-aware）与 ``price_eur_mwh`` 的 DataFrame。
    """
    if isinstance(xml_bytes, bytes):
        root = ET.fromstring(xml_bytes)
    else:
        root = ET.fromstring(xml_bytes.encode("utf-8"))

    # 命名空间随 schema 版本变化，这里用 local-name 容错匹配。
    def local(tag: str) -> str:
        return tag.split("}", 1)[-1]

    records: list[tuple[pd.Timestamp, float]] = []
    for ts in root.iter():
        if local(ts.tag) != "TimeSeries":
            continue
        for period in ts.iter():
            if local(period.tag) != "Period":
                continue
            period_start: datetime | None = None
            resolution_minutes = 60
            points: list[tuple[int, float]] = []
            for child in period:
                name = local(child.tag)
                if name == "timeInterval":
                    for ti in child:
                        if local(ti.tag) == "start" and ti.text:
                            period_start = _parse_entsoe_instant(ti.text)
                elif name == "resolution" and child.text:
                    resolution_minutes = _resolution_to_minutes(child.text)
                elif name == "Point":
                    pos: int | None = None
                    price: float | None = None
                    for pc in child:
                        pname = local(pc.tag)
                        if pname == "position" and pc.text:
                            pos = int(pc.text)
                        elif pname in ("price.amount", "price") and pc.text:
                            price = float(pc.text)
                    if pos is not None and price is not None:
                        points.append((pos, price))
            if period_start is None:
                continue
            for pos, price in points:
                ts_utc = period_start + timedelta(
                    minutes=resolution_minutes * (pos - 1)
                )
                records.append((pd.Timestamp(ts_utc), price))

    if not records:
        return pd.DataFrame(columns=["timestamp", "price_eur_mwh"])

    df = pd.DataFrame(records, columns=["timestamp", "price_eur_mwh"])
    df = df.drop_duplicates(subset="timestamp").sort_values("timestamp")
    df = df.reset_index(drop=True)
    return df


# --------------------------------------------------------------------------- #
# 合成（mock）日前电价生成器
# --------------------------------------------------------------------------- #


def generate_synthetic_prices(
    iso2: str, start_utc: datetime, end_utc: datetime
) -> pd.DataFrame:
    """生成确定性的合成逐小时日前电价。

    设计意图：用可复现（seed 由国家+起始日期决定）的方式模拟真实电价的
    关键统计特征——日内双峰、工作日/周末差异、季节性、随机波动，
    并注入少量负电价与尖峰高价，使下游 spread / 负电价小时 / 波动率等
    指标具备业务意义。

    Args:
        iso2: 国家代码（影响均价与波动水平）。
        start_utc: 起始（含）。
        end_utc: 结束（不含）。

    Returns:
        含 ``timestamp``（UTC）与 ``price_eur_mwh`` 的逐小时 DataFrame。
    """
    country = COUNTRIES[iso2]
    # 以国家与起始日期派生 seed，保证可复现且各国不同。
    seed = (hash((iso2, start_utc.date().isoformat())) & 0xFFFFFFFF)
    rng = np.random.default_rng(seed)

    index = pd.date_range(
        start=pd.Timestamp(start_utc).floor("h"),
        end=pd.Timestamp(end_utc).floor("h"),
        freq="h",
        inclusive="left",
        tz="UTC",
    )
    if len(index) == 0:
        return pd.DataFrame(columns=["timestamp", "price_eur_mwh"])

    # 国家基准均价（EUR/MWh）与波动幅度，依据画像微调。
    base_mean = {"DE": 85.0, "NL": 90.0, "BE": 88.0, "AT": 82.0}.get(iso2, 85.0)
    congestion_factor = {"low": 0.8, "medium": 1.0, "high": 1.25}[
        country.grid_congestion
    ]

    hours = index.hour.to_numpy()
    months = index.month.to_numpy()
    weekday = index.dayofweek.to_numpy()  # 0=Mon

    # 日内形态：早晚双峰（7-9 点、18-20 点），午间因光伏走低。
    diurnal = (
        12.0 * np.sin((hours - 7) / 24.0 * 2 * np.pi)
        + 18.0 * np.exp(-((hours - 19) ** 2) / 6.0)  # 晚高峰
        - 14.0 * np.exp(-((hours - 13) ** 2) / 8.0)  # 午间光伏压价
    )
    # 季节性：冬季偏高。
    seasonal = 10.0 * np.cos((months - 1) / 12.0 * 2 * np.pi)
    # 周末整体偏低。
    weekend = np.where(weekday >= 5, -8.0, 0.0)
    # 随机噪声 + 波动幅度受拥堵影响放大。
    noise = rng.normal(0.0, 14.0 * congestion_factor, size=len(index))

    prices = base_mean + diurnal + seasonal + weekend + noise

    # 注入尖峰高价（晚高峰偶发）与负电价（午间高光伏偶发）。
    spike_mask = (rng.random(len(index)) < 0.015) & (hours >= 17) & (hours <= 20)
    prices[spike_mask] += rng.uniform(80.0, 200.0, size=spike_mask.sum())

    neg_mask = (rng.random(len(index)) < 0.03) & (hours >= 11) & (hours <= 15)
    prices[neg_mask] = rng.uniform(-40.0, -1.0, size=neg_mask.sum())

    df = pd.DataFrame(
        {"timestamp": index, "price_eur_mwh": np.round(prices, 2)}
    )
    return df.reset_index(drop=True)


# --------------------------------------------------------------------------- #
# 工具函数
# --------------------------------------------------------------------------- #


def _ensure_utc(dt: datetime) -> datetime:
    """将 naive datetime 视为 UTC，aware datetime 转换为 UTC。"""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_entsoe_instant(text: str) -> datetime:
    """解析 ENTSO-E 时间字符串（如 ``2024-01-01T00:00Z``）为 UTC datetime。"""
    cleaned = text.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    return _ensure_utc(dt)


def _resolution_to_minutes(resolution: str) -> int:
    """将 ISO8601 周期（如 ``PT60M`` / ``PT15M`` / ``PT1H``）转为分钟。"""
    res = resolution.strip().upper()
    if res in ("PT60M", "PT1H"):
        return 60
    if res == "PT15M":
        return 15
    if res == "PT30M":
        return 30
    # 兜底：尝试解析 PTxxM
    if res.startswith("PT") and res.endswith("M"):
        try:
            return int(res[2:-1])
        except ValueError:
            return 60
    return 60
