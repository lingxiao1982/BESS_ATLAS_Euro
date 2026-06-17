# BESSAtlas Europe — Backend API (FastAPI)

独立储能（BESS）选址平台后端，实现 `docs/API_SPEC.md` 契约。覆盖国家、电价、
候选地块、评分、财务测算、项目 pipeline、报告导出与认证。

> 不修改 `apps/web`。上游数据来自 `data-pipeline/`（可选 seed 源）。

## 技术栈
FastAPI · SQLAlchemy 2.0 · Pydantic v2 · PyJWT(Supabase) · reportlab/python-docx ·
PostgreSQL+PostGIS（生产）/ SQLite（开发·CI）。

## 目录
```
apps/api/
├── app/
│   ├── main.py            # 应用工厂、错误封装、CORS、路由装配、startup seed
│   ├── config.py          # pydantic-settings 配置
│   ├── database.py        # 引擎/会话/Base（DB-agnostic）
│   ├── models.py          # ORM 模型（几何=GeoJSON+lat/lng）
│   ├── schemas.py         # 请求模型
│   ├── auth.py            # JWT(Supabase) + 开发态静态 token
│   ├── common.py          # 响应/错误封装、枚举、分级
│   ├── utils.py           # 日期解析
│   ├── routers/           # health/auth/countries/prices/sites/grid/scoring/revenue/pipeline/reports/admin
│   └── services/          # scoring / financial / analytics / reporting / seed
├── sql/postgis_schema.sql # 生产 PostGIS DDL
├── tests/                 # pytest（44 用例）
├── requirements.txt
└── .env.example
```

## 安装与运行
```bash
cd apps/api
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
启动后访问 OpenAPI 文档：http://localhost:8000/docs

首次启动自动建表并 seed（`AUTO_SEED=true`）：4 国 + 电价 + 候选地块 + 电网资产 + demo 项目。

## 认证
- 生产：`Authorization: Bearer <Supabase JWT>`，用 `SUPABASE_JWT_SECRET` (HS256) 校验。
- 开发（`AUTH_DEV_MODE=true`）：静态 token `dev-token`（pro）/ `dev-admin-token`（admin）。

## 主要端点（详见 `docs/API_SPEC.md`）
| 组 | 端点 |
|----|------|
| Health | `GET /api/health` |
| Auth | `GET /api/me` 🔒 |
| Countries | `GET /api/countries`、`/{code}`、`/{code}/market-summary` |
| Prices | `GET /api/prices/day-ahead`、`/analytics`；`POST /api/prices/import` 🔑admin |
| Sites | `GET /api/sites`、`/{id}`；`POST /api/sites/evaluate` |
| Grid | `GET /api/grid-assets` |
| Scoring | `POST /api/scoring/site` |
| Revenue | `POST /api/revenue/calculate`、`/compare-duration` |
| Pipeline | `GET/POST/GET{id}/PATCH/DELETE /api/pipeline/projects` 🔒 |
| Reports | `POST /api/reports/site-screening` 🔒、`GET /api/reports/{id}/download` 🔒 |
| Admin | `GET /api/admin/data-status`、`POST /api/admin/data-refresh` 🔑admin |

响应封装：成功 `{ "data": ..., "meta"?: ... }`；错误 `{ "error": { "code", "message", "details" } }`。

## 测试
```bash
cd apps/api
python -m pytest -q
```

## 生产数据库（PostGIS）
将 `DATABASE_URL` 指向 PostgreSQL，并执行 `sql/postgis_schema.sql`（含 `geometry(...,4326)`
列与 GIST 空间索引）。生产建议安装 `psycopg[binary]` 与 `geoalchemy2`（见 requirements 注释）。

## 设计说明
- **DB-agnostic**：为保证无 PostGIS 环境也能跑测试，ORM 用 JSON 存 GeoJSON + 冗余经纬度；
  生产用 PostGIS geometry 列（`sql/postgis_schema.sql`）。
- **确定性**：评分与财务测算纯函数、单元测试覆盖（API_SPEC §18.7）。
- **数据标注**：seed/估算数据均带 `data_source_type` / `data_quality`（API_SPEC §2.5）。
