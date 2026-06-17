/**
 * 通用类型：响应封装、枚举、数据质量标记。
 *
 * 严格对齐 `docs/API_SPEC.md` §2（响应/错误格式、分页、数据质量）。
 */

/** 数据来源类型（API_SPEC §2.5）。 */
export type DataSourceType = "real" | "estimated" | "mock" | "user_uploaded";

/** 数据质量（API_SPEC §2.5）。 */
export type DataQuality =
  | "complete"
  | "partial"
  | "missing"
  | "estimated"
  | "unknown";

/** 风险等级（API_SPEC §16）。 */
export type RiskLevel = "low" | "medium" | "high" | "unknown";

/** 评分等级（API_SPEC §17）。 */
export type ScoreClass = "A" | "B" | "C" | "D" | "E";

/** 用地类型。 */
export type LandUse = "industrial" | "agricultural" | "brownfield" | "mixed";

/** 项目 pipeline 阶段（API_SPEC §15）。 */
export type PipelineStage =
  | "Screening"
  | "Land Contact"
  | "Grid Pre-check"
  | "Permitting"
  | "Financial Model"
  | "IC Review"
  | "SPA / Acquisition"
  | "EPC Tender"
  | "Financing"
  | "Ready-to-build"
  | "COD";

/** 分页元信息（API_SPEC §2.4）。 */
export interface PaginationMeta {
  page: number;
  page_size: number;
  total: number;
}

/** 统一成功响应封装。`meta` 可选。 */
export interface ApiResponse<T, M = Record<string, unknown>> {
  data: T;
  meta?: M;
}

/** 统一错误封装（API_SPEC §2.2）。 */
export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
}

/** GeoJSON Point（API 响应几何使用 GeoJSON，API_SPEC §18.4）。 */
export interface GeoJSONPoint {
  type: "Point";
  coordinates: [number, number]; // [lng, lat]
}

/** GeoJSON 几何（点或多边形）。 */
export type GeoJSONGeometry =
  | GeoJSONPoint
  | { type: "Polygon"; coordinates: number[][][] }
  | Record<string, unknown>;
