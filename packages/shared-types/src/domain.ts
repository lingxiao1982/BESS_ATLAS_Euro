/**
 * 领域类型：国家、电价、地块、评分、收益、pipeline、报告。
 *
 * 字段命名严格对齐 `docs/API_SPEC.md`（snake_case）。这是前后端契约的
 * TypeScript 表达；后端 Python 以 Pydantic 镜像同一契约。
 */

import type {
  DataQuality,
  DataSourceType,
  GeoJSONGeometry,
  LandUse,
  PipelineStage,
  RiskLevel,
  ScoreClass,
} from "./common.js";

// --------------------------- Countries ----------------------------------- //

/** 国家概览（API_SPEC §5.1 / §14.1）。 */
export interface Country {
  country_code: string;
  country_name: string;
  bidding_zone: string;
  currency: "EUR";
  market_operator?: string;
  main_grid_operators?: string[];
  regulatory_summary?: string;
  opportunity_score?: number;
  score_class?: ScoreClass;
  data_source_type?: DataSourceType;
}

/** 国家市场摘要（API_SPEC §5.3）。 */
export interface MarketSummary {
  country_code: string;
  bidding_zone: string;
  period_start: string;
  period_end: string;
  average_price_eur_mwh: number;
  average_daily_spread_eur_mwh: number;
  negative_price_hours: number;
  high_price_hours: number;
  volatility_index: number;
  estimated_2h_revenue_eur_mw_year: number;
  estimated_4h_revenue_eur_mw_year: number;
  source?: string;
  data_source_type?: DataSourceType;
  data_quality?: DataQuality;
}

// --------------------------- Prices --------------------------------------- //

/** 日前电价记录（API_SPEC §6.1 / §14.2）。 */
export interface PriceRecord {
  timestamp: string;
  bidding_zone: string;
  country_code?: string;
  market_type?: "day_ahead";
  price_eur_mwh: number;
  source?: string;
  data_source_type?: DataSourceType;
}

/** 电价分析（API_SPEC §6.2）。 */
export interface PriceAnalytics {
  period: string;
  bidding_zone: string;
  average_price_eur_mwh: number;
  max_price_eur_mwh: number;
  min_price_eur_mwh: number;
  average_daily_spread_eur_mwh: number;
  negative_price_hours: number;
  high_price_hours: number;
  volatility_index: number;
  missing_hours: number;
  data_quality: DataQuality;
}

// --------------------------- Scoring -------------------------------------- //

/** 评分对象（API_SPEC §14.4）。各分量 0–100。 */
export interface ScoreObject {
  market_revenue_score: number;
  grid_connection_score: number;
  land_suitability_score: number;
  permitting_risk_score: number;
  community_sentiment_score: number;
  environmental_constraint_score: number;
  total_score: number;
}

/** 评分各维度风险摘要（站址详情）。 */
export interface RiskSummary {
  grid_risk: RiskLevel;
  land_risk: RiskLevel;
  permitting_risk: RiskLevel;
  community_risk: RiskLevel;
  environmental_risk: RiskLevel;
  revenue_risk: RiskLevel;
}

// --------------------------- Candidate Sites ------------------------------ //

/** 候选地块摘要（API_SPEC §7.1）。 */
export interface CandidateSite {
  site_id: string;
  site_name: string;
  country_code: string;
  latitude: number;
  longitude: number;
  area_m2: number;
  land_use: LandUse;
  estimated_power_mw: number;
  estimated_capacity_mwh: number;
  nearest_substation_distance_km: number;
  possible_voltage_kv: number;
  total_score: number;
  estimated_project_irr?: number;
  risk_level?: RiskLevel;
  data_source_type?: DataSourceType;
}

/** 最近变电站快照。 */
export interface NearestSubstation {
  asset_id: string;
  name: string;
  distance_km: number;
  voltage_kv: number;
}

/** 候选地块详情（API_SPEC §7.2）。 */
export interface SiteDetail extends CandidateSite {
  geometry: GeoJSONGeometry;
  nearest_substation: NearestSubstation;
  scores: ScoreObject;
  risk_summary: RiskSummary;
  red_flags: string[];
  recommended_next_actions: string[];
}

// --------------------------- Revenue -------------------------------------- //

/** 收益测算输入（API_SPEC §10.1）。 */
export interface RevenueInput {
  country_code: string;
  power_mw: number;
  capacity_mwh: number;
  capex_eur_mwh?: number;
  grid_connection_cost_eur?: number;
  opex_eur_mw_year?: number;
  round_trip_efficiency?: number;
  annual_degradation?: number;
  operating_years?: number;
  debt_ratio?: number;
  interest_rate?: number;
  loan_tenor_years?: number;
  merchant_revenue_eur_mw_year?: number;
  tolling_revenue_eur_mw_year?: number;
  discount_rate?: number;
}

/** 收益测算输出（API_SPEC §10.1）。 */
export interface RevenueOutput {
  power_mw: number;
  capacity_mwh: number;
  total_capex_eur: number;
  annual_revenue_eur: number;
  annual_opex_eur: number;
  ebitda_eur: number;
  npv_eur: number;
  project_irr: number | null;
  equity_irr: number | null;
  payback_years: number | null;
  simplified_dscr: number | null;
  disclaimer: string;
}

/** 2h/4h 时长对比单项（API_SPEC §10.2）。 */
export interface DurationComparison {
  duration_h: number;
  capacity_mwh: number;
  annual_revenue_eur: number;
  project_irr: number | null;
}

// --------------------------- Pipeline ------------------------------------- //

/** 项目 pipeline 记录（API_SPEC §11）。 */
export interface PipelineProject {
  project_id: string;
  site_id?: string;
  project_name: string;
  country_code?: string;
  power_mw?: number;
  capacity_mwh?: number;
  stage: PipelineStage;
  total_score?: number;
  estimated_irr?: number;
  risk_level?: RiskLevel;
  owner_user_id?: string;
  next_action?: string;
  due_date?: string;
  notes?: string;
  created_at?: string;
  updated_at?: string;
}

// --------------------------- Reports -------------------------------------- //

/** 报告生成请求（API_SPEC §12.1）。 */
export interface ReportRequest {
  site_id: string;
  format: "pdf" | "docx" | "markdown";
  include_financials?: boolean;
  include_disclaimer?: boolean;
}

/** 报告生成响应（API_SPEC §12.1）。 */
export interface ReportResponse {
  report_id: string;
  status: string;
  download_url: string;
  format: string;
}

// --------------------------- User ----------------------------------------- //

/** 当前用户档案（API_SPEC §4.1）。 */
export interface UserProfile {
  user_id: string;
  email: string;
  name: string;
  role: "free" | "pro" | "admin";
  organization_id?: string;
}
