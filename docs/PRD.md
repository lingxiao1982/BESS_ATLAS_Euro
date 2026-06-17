# BESS Atlas Europe — 产品需求文档 (PRD)

> 版本: 1.0.0
> 最后更新: 2026-06
> 状态: Draft for Engineering

---

## 1. 背景与愿景

欧洲独立储能（BESS, Battery Energy Storage System）市场进入高速增长期：
可再生渗透率上升带来电价波动加剧、负电价小时增多，套利与辅助服务收益空间扩大；
但项目开发面临**并网拥堵、土地稀缺、许可周期长、社区阻力、环境约束**等多重门槛。

**BESS Atlas Europe** 对标 [dvlp.energy](https://dvlp.energy)，但专注**欧洲独立储能**，
为开发商与投资商提供一个 Web-GIS 平台，用于：

- 在地图上筛选与对比候选储能项目位置；
- 量化评估电价波动、并网风险、土地限制、监管风险、社区情绪、环境约束；
- 进行 2h/4h 储能财务测算（NPV/IRR/回收期/LCOE）；
- 以项目 pipeline（看板）管理从勘察到运营的全生命周期；
- 一键导出尽调报告（PDF/Word）。

### 首发市场
德国 (DE)、荷兰 (NL)、比利时 (BE)、奥地利 (AT)。

---

## 2. 目标用户与画像

| 角色 | 关注点 | 核心诉求 |
|------|--------|----------|
| 储能开发商 (Developer) | 选址、并网、许可周期 | 快速筛掉不可行地块，锁定高潜力区域 |
| 投资/基金 (Investor) | 收益、风险、可融资性 | NPV/IRR、风险分级、对比多国机会 |
| 资产/EPC (Asset/EPC) | 工程可行性、电网容量 | 变电站距离、可用容量、连接成本 |
| 分析师 (Analyst) | 电价、市场机制 | spread/波动率/辅助服务价格趋势 |

---

## 3. 范围

### 3.1 In Scope (v1)
1. **国家概览**：四国 BESS 机会指数、装机/在建、电网拥堵、市场机制、市场基准。
2. **电价分析**：ENTSO-E 日前电价，daily/monthly spread、负/高电价小时、波动率。
3. **候选地块 (Parcels)**：地理边界、用地类型、并网信息、六维评分、估算功率/能量。
4. **评分模型**：市场/并网/土地/许可/社区/环境 + BESS 综合适宜度（可重算）。
5. **财务测算**：2h/4h 简化收益模型，含现金流、NPV、IRR、回收期、LCOE、敏感性。
6. **项目 Pipeline**：看板视图（prospect → operational），含里程碑、团队、风险。
7. **报告导出**：单项目/单地块尽调报告 PDF / Word。
8. **认证授权**：Supabase Auth (JWT) 保护写操作与敏感数据。

### 3.2 Out of Scope (v1)
- 实时市场撮合 / 交易执行；
- 实时 SCADA / 电池运行监控；
- 多语言 i18n（v1 仅英文 UI）；
- 移动端原生 App。

---

## 4. 关键用户故事

- **US-1**：作为开发商，我能在地图上按国家与最低综合分筛选地块，以便快速定位高潜力站址。
- **US-2**：作为分析师，我能查看某国近 12 个月日前电价的 spread 与波动率，以判断套利空间。
- **US-3**：作为投资人，我能对某地块输入 CAPEX/OPEX/收益流，得到 NPV/IRR/回收期与 ±20% 敏感性。
- **US-4**：作为开发经理，我能在 pipeline 看板中按阶段管理项目并查看每阶段总功率。
- **US-5**：作为用户，我能将某项目导出为 PDF/Word 尽调报告交付给投委会。
- **US-6**：作为管理员，未登录用户只能读公开数据，写操作需登录。

---

## 5. 功能需求 (FR)

| 编号 | 模块 | 需求 | 优先级 |
|------|------|------|--------|
| FR-1 | Countries | 列出四国概览，支持按 iso2 取详情（含市场基准、热点区域） | P0 |
| FR-2 | Prices | 按国家与时间区间返回日前逐小时电价 | P0 |
| FR-3 | Prices | 按国家返回日/月价格指标与周期汇总 | P0 |
| FR-4 | Parcels | 分页/筛选（country/minScore/bbox）列出地块；按 id 取详情（含 geometry） | P0 |
| FR-5 | Scoring | 返回地块评分明细；支持按自定义权重重算综合分 | P0 |
| FR-6 | Financial | POST 输入参数返回完整财务测算结果 | P0 |
| FR-7 | Pipeline | 返回按阶段分组的看板与聚合统计 | P0 |
| FR-8 | Projects | 列表/详情（里程碑、团队、财务快照、风险） | P1 |
| FR-9 | Reports | 导出项目尽调报告 PDF/Word | P1 |
| FR-10 | Auth | JWT 鉴权，区分公开读与受保护写 | P1 |

---

## 6. 非功能需求 (NFR)

| 类别 | 要求 |
|------|------|
| 性能 | 列表类 API P95 < 300ms（万级地块、分页）；地图 bbox 查询走空间索引 |
| 可扩展 | 数据层 PostGIS，空间字段 GIST 索引；新增国家无需改表结构 |
| 一致性 | 所有货币 EUR、功率 MW、能量 MWh、面积 **m²**（与 API_SPEC `area_m2` 一致；前端可换算为 ha 展示）；坐标 WGS84 (EPSG:4326) |
| 安全 | JWT 校验；写操作鉴权；CORS 白名单；输入校验（pydantic） |
| 可测试 | 全 API 具备 pytest 覆盖；可在无 PostGIS 的环境用 SQLite 运行测试 |
| 可观测 | `/health` 健康检查；结构化日志 |
| 可移植 | `DATABASE_URL` 驱动；生产 PostGIS，开发/CI SQLite |

---

## 7. 系统架构

```
┌────────────┐     REST/JSON      ┌──────────────────────────┐
│  apps/web  │ ─────────────────► │      apps/api (FastAPI)   │
│  Next.js   │ ◄───────────────── │  routers / services       │
└────────────┘                    │  schemas (pydantic)       │
                                  │  SQLAlchemy ORM           │
┌────────────────┐  seed JSON/CSV │            │              │
│ data-pipeline  │ ──────────────►│            ▼              │
│ (ENTSO-E +评分) │                │  PostgreSQL + PostGIS     │
└────────────────┘                │  (dev/CI: SQLite)         │
                                  └──────────────────────────┘
            Auth: Supabase (JWT, HS256)   Report: reportlab / python-docx
```

- **apps/api**：本次交付的 FastAPI 后端，依赖 `docs/API_SPEC.md` 契约。
- **data-pipeline**：上游数据与算法（已交付），产出 mock CSV/Parquet/JSON 作为 seed 源。
- **数据库**：生产 PostgreSQL + PostGIS；为保证 CI/本地测试可运行，模型设计为 DB-agnostic，
  几何以 GeoJSON(JSON) + lat/lng 存储，生产 PostGIS DDL 见 `DATA_DICTIONARY.md` 与 `sql/postgis_schema.sql`。

---

## 8. 数据来源

| 数据 | 来源 | 频率 |
|------|------|------|
| 日前电价 | ENTSO-E Transparency Platform (A44) | 每日 |
| 价格指标 | data-pipeline 计算 | 每日 |
| 地块/评分 | data-pipeline mock（v1）→ 真实地籍/电网数据（后续） | 批 |
| 市场基准 | 公开行业经验值（v1） | 季度 |

---

## 9. 里程碑

| 阶段 | 内容 |
|------|------|
| M1 | 文档（PRD/API_SPEC/DATA_DICTIONARY）+ 数据库设计 |
| M2 | FastAPI 骨架 + seed + countries/prices/parcels API |
| M3 | scoring/financial/pipeline API |
| M4 | 报告导出 + 认证 + 测试完善 |

---

## 10. 验收标准

- `docs/` 三份文档齐备且与实现一致；
- 六大 API 组（countries/prices/parcels/scoring/financial/pipeline）实现并通过 pytest；
- 响应结构符合 `docs/API_SPEC.md`；
- 不修改 `apps/web`；
- 提供 Final Delivery Report。
