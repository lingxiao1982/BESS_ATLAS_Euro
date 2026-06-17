# database/

BESSAtlas Europe 数据库迁移与 schema（**PostgreSQL 16 + PostGIS 3.4**）。
所有权：Claude Code（AGENT_TASKS §7）。

## 目录
```
database/
├── alembic.ini                       # Alembic 配置（连接串走 DATABASE_URL）
├── requirements.txt                  # alembic / sqlalchemy / psycopg
├── init/
│   └── 01_enable_postgis.sql         # Docker 首启自动启用 PostGIS 扩展
└── migrations/
    ├── env.py                        # 从 DATABASE_URL 读取连接，原生 SQL 迁移
    ├── script.py.mako
    └── versions/
        └── 0001_initial_postgis.py   # 初始 8 张表 + GIST 空间索引
```

## 表（详见 docs/DATA_DICTIONARY.md）
`countries` · `price_records` · `candidate_sites` · `grid_assets` · `pipeline_projects` · `users` · `reports` · `jobs`

## 使用
```bash
pip install -r database/requirements.txt
export DATABASE_URL="postgresql+psycopg://bessatlas:bessatlas@localhost:5432/bessatlas"

cd database
alembic upgrade head          # 应用迁移
alembic downgrade -1          # 回滚一步
alembic revision -m "xxx"     # 新建迁移（注意：当前用原生 SQL 风格）
```

## 设计说明
- **几何**：生产态使用 PostGIS `geometry(...,4326)` + GIST 索引；
  开发/测试态 `apps/api` 默认 SQLite，几何以 JSON(GeoJSON) 存储（见下方“已知差异”）。
- **凭证**：连接串只通过 `DATABASE_URL` 注入，不在仓库中硬编码（AGENT_TASKS §18）。
- **迁移风格**：初始迁移使用原生 SQL（`op.execute`），使 `database/` 不依赖
  `apps/api` 模型，遵守目录所有权边界。

## 已知差异（待对齐，见下一步任务）
`apps/api` 当前以 ORM `create_all()` + JSON 几何在 SQLite/Postgres 上自举；
本目录的 Alembic 迁移是 PostGIS 生产 schema。两者需在接入真实 PostGIS 时
统一（建议引入 GeoAlchemy2，让 ORM 直接映射 `geometry` 列，并以 Alembic 为唯一 schema 来源）。
