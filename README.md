# BESSAtlas Europe

面向德国(DE)、荷兰(NL)、比利时(BE)、奥地利(AT)**独立储能电站(BESS)**的
Web-GIS 与投资情报平台 monorepo——用于选址筛选、电价波动分析、并网/土地/监管/
社区/环境风险评估与财务收益测算。

> 契约来源：`docs/API_SPEC.md`。协作规则：`docs/AGENT_TASKS.md`。验收标准：`docs/ACCEPTANCE.md`。

## 仓库结构

```text
bessatlas-europe/
├── apps/
│   ├── web/                  # Next.js 前端 Web-GIS（Cursor 所有）
│   └── api/                  # FastAPI 后端（Claude Code 所有）
├── packages/
│   ├── shared-types/         # 前后端共享 TS 类型（共享，需协调）
│   ├── data-pipeline/        # TS 数据管道：ENTSO-E/指标/mock（Codex 所有）
│   ├── scoring-engine/       # TS 评分引擎（Codex 所有）
│   ├── revenue-engine/       # TS 收益引擎（Codex 所有）
│   └── report-generator/     # 报告生成器占位（Claude Code 所有）
├── database/                 # PostgreSQL + PostGIS 迁移（Claude Code 所有）
├── data-pipeline/            # 已归档 → archive/data-pipeline-python/
├── docs/                     # PRD / API_SPEC / ACCEPTANCE / AGENT_TASKS / DATA_DICTIONARY
├── tests/                    # 跨包测试协调
└── docker-compose.yml        # 本地基础设施（db + migrate + api）
```

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Next.js 16、TypeScript、Tailwind v4、shadcn/ui、MapLibre GL、Recharts |
| 后端 | FastAPI、SQLAlchemy 2.0、Pydantic、PyJWT |
| 数据库 | PostgreSQL 16 + PostGIS 3.4（开发态可回退 SQLite） |
| 鉴权 | Supabase Auth（JWT HS256；后端含 dev-mode 静态 token） |
| 报告 | ReportLab(PDF) / python-docx(Word) / Markdown |
| 数据/算法 | TypeScript（packages/*）；后端内置自洽实现 |

## 快速开始

### 1) 前端（mock 数据）
```bash
npm install
npm run dev               # http://localhost:3000
```

### 2) 后端（SQLite，零配置）
```bash
cd apps/api
pip install -r requirements.txt
uvicorn app.main:app --reload    # http://localhost:8000  (/docs 为 OpenAPI)
```

### 3) 全栈（Docker：Postgres+PostGIS）
```bash
cp .env.example .env
docker compose up -d db
docker compose run --rm migrate
docker compose up -d api
curl http://localhost:8000/api/health      # {"status":"ok"}
```

## 测试

```bash
# 后端
cd apps/api && pytest

# TS 数据管道
npm run test:data
```

## 数据真实性

所有 mock 数据均按 `data_source_type`（`real|estimated|mock|user_uploaded`）与
`data_quality` 标注，前端展示数据状态徽章（ACCEPTANCE §AC-GLOBAL-003）。

## 文档

- `docs/PRD.md` — 产品需求
- `docs/API_SPEC.md` — API 契约（唯一来源）
- `docs/API_SPEC_CHANGELOG.md` — 契约变更记录
- `docs/ACCEPTANCE.md` — 验收标准
- `docs/AGENT_TASKS.md` — 多 agent 协作与目录所有权
- `docs/DATA_DICTIONARY.md` — 数据库数据字典

## 安全

- 不提交任何密钥；凭证经环境变量注入（见 `.env.example`）。
- 受保护端点需鉴权；管理端点需 `admin` 角色。
