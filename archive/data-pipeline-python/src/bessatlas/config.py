"""项目级常量与配置。

集中管理目标国家、ENTSO-E 竞价区映射、评分权重与市场基准，
避免在各模块中散落 magic number，便于后续调参与维护。
"""

from __future__ import annotations

from dataclasses import dataclass, field

# --------------------------------------------------------------------------- #
# 目标国家定义
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Country:
    """单个目标国家的静态画像。

    属性多为评分与 mock 生成所需的基准值，来源为公开行业经验值
    （非实时数据），仅用于演示与前端联调。
    """

    iso2: str
    name: str
    region: str
    #: ENTSO-E 日前电价竞价区 EIC 代码（用于 API in/out Domain）
    bidding_zone_eic: str
    #: 竞价区时区（用于本地日界划分）
    timezone: str
    centroid: tuple[float, float]  # (lat, lng)
    bbox: tuple[float, float, float, float]  # (west, south, east, north)

    # --- 市场机制与容量 (mock 行业基准) --- #
    market_mechanisms: tuple[str, ...]
    installed_bess_mw: float
    pipeline_bess_mw: float
    grid_congestion: str  # low | medium | high

    # --- 评分输入基准 (0-1 归一化前的原始画像) --- #
    avg_permitting_months: float
    grid_operator_count: int
    community_acceptance: float  # 0-1，越高越支持储能
    land_availability: float  # 0-1，越高越易获得土地
    environmental_pressure: float  # 0-1，越高约束越强（评分时反向）

    # --- 市场收益基准 (EUR) --- #
    avg_fcr_price_eur_mw: float
    avg_afrr_price_eur_mw: float
    avg_capacity_payment_eur_mw_y: float
    avg_land_lease_eur_ha_y: float
    avg_grid_connection_eur_mw: float


#: 四个目标市场。数值为公开经验基准，用于 mock 与评分演示。
COUNTRIES: dict[str, Country] = {
    "DE": Country(
        iso2="DE",
        name="Germany",
        region="Western Europe",
        bidding_zone_eic="10Y1001A1001A82H",  # DE-LU
        timezone="Europe/Berlin",
        centroid=(51.1657, 10.4515),
        bbox=(5.87, 47.27, 15.04, 55.06),
        market_mechanisms=("FCR", "aFRR", "mFRR", "wholesale_arbitrage"),
        installed_bess_mw=1800.0,
        pipeline_bess_mw=12000.0,
        grid_congestion="high",
        avg_permitting_months=14.0,
        grid_operator_count=4,
        community_acceptance=0.62,
        land_availability=0.55,
        environmental_pressure=0.45,
        avg_fcr_price_eur_mw=95000.0,
        avg_afrr_price_eur_mw=70000.0,
        avg_capacity_payment_eur_mw_y=0.0,  # DE 暂无集中容量市场
        avg_land_lease_eur_ha_y=2500.0,
        avg_grid_connection_eur_mw=85000.0,
    ),
    "NL": Country(
        iso2="NL",
        name="Netherlands",
        region="Western Europe",
        bidding_zone_eic="10YNL----------L",
        timezone="Europe/Amsterdam",
        centroid=(52.1326, 5.2913),
        bbox=(3.36, 50.75, 7.23, 53.55),
        market_mechanisms=("FCR", "aFRR", "wholesale_arbitrage"),
        installed_bess_mw=330.0,
        pipeline_bess_mw=6000.0,
        grid_congestion="high",  # 荷兰电网拥堵 (netcongestie) 严重
        avg_permitting_months=10.0,
        grid_operator_count=8,
        community_acceptance=0.68,
        land_availability=0.40,  # 土地稀缺
        environmental_pressure=0.55,
        avg_fcr_price_eur_mw=90000.0,
        avg_afrr_price_eur_mw=65000.0,
        avg_capacity_payment_eur_mw_y=0.0,
        avg_land_lease_eur_ha_y=4000.0,
        avg_grid_connection_eur_mw=110000.0,
    ),
    "BE": Country(
        iso2="BE",
        name="Belgium",
        region="Western Europe",
        bidding_zone_eic="10YBE----------2",
        timezone="Europe/Brussels",
        centroid=(50.5039, 4.4699),
        bbox=(2.51, 49.50, 6.41, 51.50),
        market_mechanisms=("FCR", "aFRR", "capacity_market", "wholesale_arbitrage"),
        installed_bess_mw=900.0,
        pipeline_bess_mw=3000.0,
        grid_congestion="medium",
        avg_permitting_months=12.0,
        grid_operator_count=3,
        community_acceptance=0.60,
        land_availability=0.45,
        environmental_pressure=0.50,
        avg_fcr_price_eur_mw=88000.0,
        avg_afrr_price_eur_mw=60000.0,
        avg_capacity_payment_eur_mw_y=30000.0,  # CRM 容量市场
        avg_land_lease_eur_ha_y=3500.0,
        avg_grid_connection_eur_mw=100000.0,
    ),
    "AT": Country(
        iso2="AT",
        name="Austria",
        region="Western Europe",
        bidding_zone_eic="10YAT-APG------L",
        timezone="Europe/Vienna",
        centroid=(47.5162, 14.5501),
        bbox=(9.53, 46.37, 17.16, 49.02),
        market_mechanisms=("FCR", "aFRR", "wholesale_arbitrage"),
        installed_bess_mw=200.0,
        pipeline_bess_mw=1500.0,
        grid_congestion="medium",
        avg_permitting_months=11.0,
        grid_operator_count=3,
        community_acceptance=0.66,
        land_availability=0.50,
        environmental_pressure=0.60,  # 阿尔卑斯地区环境约束高
        avg_fcr_price_eur_mw=85000.0,
        avg_afrr_price_eur_mw=58000.0,
        avg_capacity_payment_eur_mw_y=0.0,
        avg_land_lease_eur_ha_y=2200.0,
        avg_grid_connection_eur_mw=80000.0,
    ),
}

#: 目标国家 ISO2 顺序（输出排序使用）
TARGET_ISO2: tuple[str, ...] = ("DE", "NL", "BE", "AT")


# --------------------------------------------------------------------------- #
# 评分权重
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class SuitabilityWeights:
    """BESS 综合适宜度各维度权重。

    设计意图：市场收益与并网可行性是独立储能商业成立的核心，权重最高；
    许可与环境约束决定项目能否落地，权重次之；土地与社区为辅助因子。
    权重之和应为 1.0（构造时校验）。
    """

    # Matches docs/ACCEPTANCE.md AC-SCORE-002 exactly.
    market: float = 0.25
    grid: float = 0.25
    permitting: float = 0.15
    land: float = 0.15
    environmental: float = 0.10
    community: float = 0.10

    def __post_init__(self) -> None:
        total = (
            self.market
            + self.grid
            + self.permitting
            + self.land
            + self.environmental
            + self.community
        )
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"SuitabilityWeights 之和必须为 1.0，当前为 {total}")


DEFAULT_WEIGHTS = SuitabilityWeights()


# --------------------------------------------------------------------------- #
# 电价指标阈值
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class PriceThresholds:
    """电价指标计算阈值（单位 EUR/MWh）。"""

    #: 低于该值视为“负/超低电价”小时（储能充电收益窗口）
    negative_price_ceiling: float = 0.0
    #: 高于该值视为“高电价”小时（储能放电收益窗口）
    high_price_floor: float = 120.0


DEFAULT_THRESHOLDS = PriceThresholds()


# --------------------------------------------------------------------------- #
# BESS 技术与经济默认参数
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class BessTechParams:
    """简化收益模型使用的 BESS 技术经济默认参数。"""

    round_trip_efficiency: float = 0.86  # 往返效率
    annual_cycles: int = 365  # 每日一次套利循环（保守）
    availability: float = 0.97  # 可用率
    degradation_percent_y: float = 2.0  # 年衰减
    capex_eur_per_mwh: float = 250000.0  # 电池系统 CAPEX (EUR/MWh)
    opex_eur_per_mw_y: float = 12000.0  # 固定 OPEX (EUR/MW/年)
    project_life_years: int = 15
    discount_rate_percent: float = 8.0


DEFAULT_BESS_PARAMS = BessTechParams()


# --------------------------------------------------------------------------- #
# ENTSO-E API
# --------------------------------------------------------------------------- #

ENTSOE_BASE_URL = "https://web-api.tp.entsoe.eu/api"
ENTSOE_DAYAHEAD_DOCUMENT_TYPE = "A44"  # Day-ahead prices
#: 环境变量名：ENTSO-E Restful API security token
ENTSOE_TOKEN_ENV = "ENTSOE_API_TOKEN"
