# BESS Atlas Europe — 数据字典 (Data Dictionary)

> 版本: 1.0.0
> 范围: `apps/api` 后端数据库
> 坐标系: WGS84 (EPSG:4326) · 货币: EUR · 功率: MW · 能量: MWh · 面积: m²

---

## 0. 约定

- **生产数据库**：PostgreSQL 15+ 与 PostGIS 3.x。几何列使用 `geometry(...,4326)` 并建 GIST 索引。
- **开发 / CI**：为保证无 PostGIS 环境也能运行测试，ORM 模型设计为 **DB-agnostic**——
  几何以 **GeoJSON(JSON)** 存储，并冗余 `latitude` / `longitude` 数值列；
  生产 PostGIS DDL 见本文件附录与 `apps/api/sql/postgis_schema.sql`。
- **时间**：全部 UTC，`TIMESTAMPTZ`。
- **数据质量**：分析类表带 `source` / `data_source_type` / `data_quality`，
  取值见 API_SPEC §2.5。

枚举：
- `data_source_type`: `real | estimated | mock | user_uploaded`
- `data_quality`: `complete | partial | missing | estimated | unknown`
- `pipeline stage`: `Screening | Land Contact | Grid Pre-check | Permitting | Financial Model | IC Review | SPA / Acquisition | EPC Tender | Financing | Ready-to-build | COD`
- `risk_level`: `low | medium | high | unknown`
- `score_class`: `A(80-100) | B(65-79) | C(50-64) | D(35-49) | E(0-34)`
- `land_use`: `industrial | agricultural | brownfield | mixed`

---

## 1. `countries` — 国家与市场主数据

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| country_code | VARCHAR(2) | PK | ISO 3166-1 alpha-2（DE/NL/BE/AT） |
| country_name | VARCHAR | NOT NULL | 显示名 |
| bidding_zone | VARCHAR | NOT NULL | 竞价区（如 DE-LU） |
| currency | VARCHAR(3) | NOT NULL, default EUR | 货币 |
| market_operator | VARCHAR | | 交易所（如 EPEX SPOT） |
| main_grid_operators | JSONB | | TSO/DSO 列表 |
| regulatory_summary | TEXT | | 许可与监管概述 |
| opportunity_score | NUMERIC(5,2) | | 国家机会指数 0–100 |
| score_class | CHAR(1) | | A–E（由 opportunity_score 派生） |
| bidding_zone_eic | VARCHAR | | ENTSO-E EIC 代码 |
| centroid_lat / centroid_lng | DOUBLE | | 地图标注中心 |
| bbox | JSONB | | [west, south, east, north] |
| data_source_type | VARCHAR | default estimated | 数据来源类型 |

---

## 2. `price_records` — 日前电价时序

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | BIGINT | PK, autoincrement | |
| timestamp | TIMESTAMPTZ | NOT NULL | 小时起点 (UTC) |
| country_code | VARCHAR(2) | FK→countries | |
| bidding_zone | VARCHAR | NOT NULL, index | |
| market_type | VARCHAR | default day_ahead | 市场类型 |
| price_eur_mwh | NUMERIC(10,2) | NOT NULL | 电价 EUR/MWh（可为负） |
| source | VARCHAR | | 如 ENTSO-E |
| data_source_type | VARCHAR | | real/mock/... |

索引：`ix_price_zone_ts (bidding_zone, timestamp)`，支持区间时序查询。

---

## 3. `candidate_sites` — 候选地块

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| site_id | VARCHAR | PK | 站址 ID |
| site_name | VARCHAR | NOT NULL | |
| country_code | VARCHAR(2) | FK→countries, index | |
| latitude / longitude | DOUBLE | NOT NULL | 质心（冗余，便于非空间查询） |
| geometry | JSONB | | GeoJSON（生产为 `geometry(Geometry,4326)`） |
| area_m2 | NUMERIC | | 面积 m² |
| land_use | VARCHAR | | 用地类型 |
| estimated_power_mw | NUMERIC | | 估算功率 |
| estimated_capacity_mwh | NUMERIC | | 估算能量 |
| nearest_substation_distance_km | NUMERIC | | 最近变电站距离 |
| possible_voltage_kv | INT | | 可接入电压 |
| nearest_substation | JSONB | | 最近变电站详情快照 |
| scores | JSONB | NOT NULL | Score Object（六维 + total_score） |
| total_score | NUMERIC(5,2) | index | 综合分（冗余，便于筛选/排序） |
| score_class | CHAR(1) | | A–E |
| estimated_project_irr | NUMERIC | | 估算 IRR（小数，如 0.098） |
| risk_level | VARCHAR | | low/medium/high |
| risk_summary | JSONB | | 各维度风险等级 |
| red_flags | JSONB | | 风险提示 |
| recommended_next_actions | JSONB | | 建议动作 |
| data_source_type | VARCHAR | default mock | |

> **Score Object**（`scores` 与 API §14.4）：`market_revenue_score, grid_connection_score, land_suitability_score, permitting_risk_score, community_sentiment_score, environmental_constraint_score, total_score`，均 0–100。

---

## 4. `grid_assets` — 电网资产（变电站/线路）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| asset_id | VARCHAR | PK | |
| asset_type | VARCHAR | NOT NULL | substation/line/transformer |
| name | VARCHAR | | |
| country_code | VARCHAR(2) | FK→countries, index | |
| voltage_kv | INT | | 电压 |
| operator | VARCHAR | | 运营商 |
| latitude / longitude | DOUBLE | | 点资产坐标 |
| geometry | JSONB | | GeoJSON |
| source | VARCHAR | | 如 OpenStreetMap |
| data_source_type | VARCHAR | | |
| data_quality | VARCHAR | | |

---

## 5. `pipeline_projects` — 项目 pipeline（受保护，按用户/组织隔离）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| project_id | VARCHAR | PK | |
| site_id | VARCHAR | FK→candidate_sites | 关联地块 |
| project_name | VARCHAR | NOT NULL | |
| country_code | VARCHAR(2) | index | |
| power_mw | NUMERIC | | |
| capacity_mwh | NUMERIC | | |
| stage | VARCHAR | NOT NULL | pipeline stage 枚举 |
| total_score | NUMERIC(5,2) | | |
| estimated_irr | NUMERIC | | |
| risk_level | VARCHAR | | |
| owner_user_id | VARCHAR | index | 所有者 |
| organization_id | VARCHAR | index | 组织（多租户隔离） |
| next_action | VARCHAR | | |
| due_date | DATE | | |
| notes | TEXT | | |
| created_at / updated_at | TIMESTAMPTZ | | |

---

## 6. `users` — 用户档案（Auth 之外的业务档案）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| user_id | VARCHAR | PK | 与 Supabase `sub` 对应 |
| email | VARCHAR | UNIQUE | |
| name | VARCHAR | | |
| role | VARCHAR | default free | free/pro/admin |
| organization_id | VARCHAR | index | |

> 认证由 Supabase / JWT 负责，本表保存业务侧角色与组织映射。

---

## 7. `reports` — 报告记录

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| report_id | VARCHAR | PK | |
| site_id | VARCHAR | | |
| project_id | VARCHAR | | |
| format | VARCHAR | | pdf/docx/markdown |
| file_path | VARCHAR | | 生成文件路径 |
| content | TEXT | | markdown 文本（如适用） |
| owner_user_id | VARCHAR | index | |
| created_at | TIMESTAMPTZ | | |

---

## 8. `jobs` — 异步任务（价格导入/数据刷新）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| job_id | VARCHAR | PK | |
| job_type | VARCHAR | | price_import/data_refresh/scoring |
| status | VARCHAR | | queued/running/success/failed |
| params | JSONB | | 入参快照 |
| created_at | TIMESTAMPTZ | | |

---

## 附录 A：PostGIS 生产建表要点

生产环境将 `geometry` 列改为真正的 PostGIS 类型并建空间索引：

```sql
CREATE EXTENSION IF NOT EXISTS postgis;

ALTER TABLE candidate_sites
  ADD COLUMN geom geometry(Geometry, 4326);
CREATE INDEX ix_sites_geom ON candidate_sites USING GIST (geom);

ALTER TABLE grid_assets
  ADD COLUMN geom geometry(Geometry, 4326);
CREATE INDEX ix_grid_geom ON grid_assets USING GIST (geom);
```

bbox 查询示例（地图视窗）：

```sql
SELECT * FROM candidate_sites
WHERE geom && ST_MakeEnvelope(:west, :south, :east, :north, 4326);
```

完整 DDL 见 `apps/api/sql/postgis_schema.sql`。

---

## 附录 B：与 data-pipeline 字段映射

后端 seed 可消费 `data-pipeline/output` 产物，字段映射如下：

| data-pipeline | apps/api |
|---------------|----------|
| `iso2` | `country_code` |
| `prices_dayahead.timestamp/price_eur_mwh` | `price_records.timestamp/price_eur_mwh` |
| `parcels.scores.{grid,land,market,...}` | `candidate_sites.scores.{grid_connection_score,...}` |
| `parcels.areaHa` (ha) | `candidate_sites.area_m2`（×10000） |
| `scores.overall` | `total_score` |
