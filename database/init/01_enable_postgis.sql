-- Docker Postgres 容器首次启动时自动执行（挂载到 /docker-entrypoint-initdb.d/）。
-- 仅负责启用扩展；表结构由 Alembic 迁移（database/migrations）创建。
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
