# @bessatlas/shared-types

BESSAtlas Europe 前后端**共享 TypeScript 类型**，是 `docs/API_SPEC.md` 契约的类型表达。

## 所有权
共享包（AGENT_TASKS §12）。任何修改须：
1. 与 `docs/API_SPEC.md` 保持一致；
2. 文档化变更并同步更新前端 mock（`apps/web`）与后端 schema（`apps/api`）；
3. 集成开始后避免破坏性变更。

## 内容
- `src/common.ts`：响应/错误封装、分页、枚举（DataSourceType / DataQuality / RiskLevel / ScoreClass / PipelineStage / LandUse）、GeoJSON。
- `src/domain.ts`：Country、MarketSummary、PriceRecord、PriceAnalytics、ScoreObject、CandidateSite、SiteDetail、RevenueInput/Output、PipelineProject、ReportRequest/Response、UserProfile。

## 使用
```ts
import type { CandidateSite, ApiResponse } from "@bessatlas/shared-types";

type SitesResponse = ApiResponse<CandidateSite[], { page: number; page_size: number; total: number }>;
```

## 构建
```bash
npm run build --workspace=packages/shared-types
```

## 说明
后端为 Python（`apps/api`），无法直接 import 本包；后端以 Pydantic 模型镜像同一契约。
两端的唯一事实来源是 `docs/API_SPEC.md`。
