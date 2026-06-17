"""请求/响应 Pydantic 模型。

仅对**写入/计算**类端点定义入参模型；读取端点直接返回 dict（封装于 {data,meta}）。
字段命名严格对齐 docs/API_SPEC.md。
"""

from __future__ import annotations

from pydantic import BaseModel, Field


# --------------------------- Sites ---------------------------------------- #
class SiteEvaluateRequest(BaseModel):
    country_code: str
    latitude: float
    longitude: float
    area_m2: float = Field(gt=0)
    land_use: str = "industrial"
    target_power_mw: float = Field(gt=0)
    target_capacity_mwh: float = Field(gt=0)


# --------------------------- Scoring -------------------------------------- #
class ScoringInputs(BaseModel):
    country_code: str
    bidding_zone: str | None = None
    average_daily_spread_eur_mwh: float | None = None
    negative_price_hours: int | None = None
    high_price_hours: int | None = None
    volatility_index: float | None = None
    nearest_substation_distance_km: float | None = None
    possible_voltage_kv: int | None = None
    area_m2: float | None = None
    land_use: str = "mixed"
    environmental_restriction: bool = False
    community_sentiment_index: float | None = None
    permitting_months: float | None = None
    grid_available_capacity_mw: float = 100.0
    grid_congestion: str = "medium"


class ScoringSiteRequest(BaseModel):
    site_id: str | None = None
    inputs: ScoringInputs


# --------------------------- Revenue -------------------------------------- #
class RevenueCalculateRequest(BaseModel):
    country_code: str
    power_mw: float = Field(gt=0)
    capacity_mwh: float = Field(gt=0)
    capex_eur_mwh: float = 350000.0
    grid_connection_cost_eur: float = 0.0
    opex_eur_mw_year: float = 25000.0
    round_trip_efficiency: float = 0.86
    annual_degradation: float = 0.025
    operating_years: int = 15
    debt_ratio: float = 0.70
    interest_rate: float = 0.055
    loan_tenor_years: int = 12
    merchant_revenue_eur_mw_year: float | None = None
    tolling_revenue_eur_mw_year: float = 0.0
    discount_rate: float = 0.08


class RevenueCompareRequest(BaseModel):
    country_code: str
    power_mw: float = Field(gt=0)
    durations_h: list[float] = Field(default_factory=lambda: [2.0, 4.0])
    capex_eur_mwh: float = 350000.0
    opex_eur_mw_year: float = 25000.0
    discount_rate: float = 0.08


# --------------------------- Pipeline ------------------------------------- #
class PipelineCreateRequest(BaseModel):
    site_id: str | None = None
    project_name: str
    power_mw: float | None = None
    capacity_mwh: float | None = None
    stage: str = "Screening"
    next_action: str | None = None
    due_date: str | None = None
    notes: str | None = None


class PipelineUpdateRequest(BaseModel):
    stage: str | None = None
    next_action: str | None = None
    due_date: str | None = None
    notes: str | None = None
    project_name: str | None = None


# --------------------------- Reports -------------------------------------- #
class ReportRequest(BaseModel):
    site_id: str
    format: str = "pdf"  # pdf | docx | markdown
    include_financials: bool = True
    include_disclaimer: bool = True


# --------------------------- Admin / Prices ------------------------------- #
class PriceImportRequest(BaseModel):
    source: str = "ENTSO-E"
    bidding_zone: str
    from_date: str
    to_date: str


class AdminRefreshRequest(BaseModel):
    job_type: str
    country_code: str | None = None
    from_date: str | None = None
    to_date: str | None = None
