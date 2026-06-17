-- BESSAtlas Europe — PostgreSQL + PostGIS 生产建表 DDL
-- 与 docs/DATA_DICTIONARY.md 对齐。开发/CI 使用 SQLAlchemy + SQLite，
-- 几何以 GeoJSON(JSON) 存储；生产使用本 DDL 的 PostGIS geometry 列与 GIST 索引。

CREATE EXTENSION IF NOT EXISTS postgis;

-- 1. 国家与市场主数据
CREATE TABLE IF NOT EXISTS countries (
    country_code        VARCHAR(2) PRIMARY KEY,
    country_name        TEXT NOT NULL,
    bidding_zone        TEXT NOT NULL,
    bidding_zone_eic    TEXT,
    currency            VARCHAR(3) NOT NULL DEFAULT 'EUR',
    market_operator     TEXT,
    main_grid_operators JSONB DEFAULT '[]'::jsonb,
    regulatory_summary  TEXT,
    opportunity_score   NUMERIC(5,2),
    score_class         CHAR(1),
    centroid            geometry(Point, 4326),
    bbox                JSONB,
    data_source_type    TEXT DEFAULT 'estimated'
);

-- 2. 日前电价时序
CREATE TABLE IF NOT EXISTS price_records (
    id               BIGSERIAL PRIMARY KEY,
    timestamp        TIMESTAMPTZ NOT NULL,
    country_code     VARCHAR(2) REFERENCES countries(country_code),
    bidding_zone     TEXT NOT NULL,
    market_type      TEXT NOT NULL DEFAULT 'day_ahead',
    price_eur_mwh    NUMERIC(10,2) NOT NULL,
    source           TEXT,
    data_source_type TEXT DEFAULT 'mock'
);
CREATE INDEX IF NOT EXISTS ix_price_zone_ts
    ON price_records (bidding_zone, timestamp);

-- 3. 候选地块
CREATE TABLE IF NOT EXISTS candidate_sites (
    site_id                        TEXT PRIMARY KEY,
    site_name                      TEXT NOT NULL,
    country_code                   VARCHAR(2) REFERENCES countries(country_code),
    latitude                       DOUBLE PRECISION NOT NULL,
    longitude                      DOUBLE PRECISION NOT NULL,
    geom                           geometry(Geometry, 4326),
    area_m2                        NUMERIC,
    land_use                       TEXT,
    estimated_power_mw             NUMERIC,
    estimated_capacity_mwh         NUMERIC,
    nearest_substation_distance_km NUMERIC,
    possible_voltage_kv            INTEGER,
    nearest_substation             JSONB,
    scores                         JSONB NOT NULL,
    total_score                    NUMERIC(5,2),
    score_class                    CHAR(1),
    estimated_project_irr          NUMERIC,
    risk_level                     TEXT,
    risk_summary                   JSONB,
    red_flags                      JSONB,
    recommended_next_actions       JSONB,
    data_source_type               TEXT DEFAULT 'mock'
);
CREATE INDEX IF NOT EXISTS ix_sites_geom ON candidate_sites USING GIST (geom);
CREATE INDEX IF NOT EXISTS ix_sites_country ON candidate_sites (country_code);
CREATE INDEX IF NOT EXISTS ix_sites_score ON candidate_sites (total_score);

-- 4. 电网资产
CREATE TABLE IF NOT EXISTS grid_assets (
    asset_id         TEXT PRIMARY KEY,
    asset_type       TEXT NOT NULL,
    name             TEXT,
    country_code     VARCHAR(2) REFERENCES countries(country_code),
    voltage_kv       INTEGER,
    operator         TEXT,
    latitude         DOUBLE PRECISION,
    longitude        DOUBLE PRECISION,
    geom             geometry(Geometry, 4326),
    source           TEXT,
    data_source_type TEXT DEFAULT 'estimated',
    data_quality     TEXT DEFAULT 'partial'
);
CREATE INDEX IF NOT EXISTS ix_grid_geom ON grid_assets USING GIST (geom);

-- 5. 项目 pipeline
CREATE TABLE IF NOT EXISTS pipeline_projects (
    project_id      TEXT PRIMARY KEY,
    site_id         TEXT REFERENCES candidate_sites(site_id),
    project_name    TEXT NOT NULL,
    country_code    VARCHAR(2),
    power_mw        NUMERIC,
    capacity_mwh    NUMERIC,
    stage           TEXT NOT NULL,
    total_score     NUMERIC(5,2),
    estimated_irr   NUMERIC,
    risk_level      TEXT,
    owner_user_id   TEXT NOT NULL,
    organization_id TEXT,
    next_action     TEXT,
    due_date        DATE,
    notes           TEXT,
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_proj_owner ON pipeline_projects (owner_user_id);
CREATE INDEX IF NOT EXISTS ix_proj_org ON pipeline_projects (organization_id);

-- 6. 用户档案
CREATE TABLE IF NOT EXISTS users (
    user_id         TEXT PRIMARY KEY,
    email           TEXT UNIQUE,
    name            TEXT,
    role            TEXT DEFAULT 'free',
    organization_id TEXT
);

-- 7. 报告
CREATE TABLE IF NOT EXISTS reports (
    report_id     TEXT PRIMARY KEY,
    site_id       TEXT,
    project_id    TEXT,
    format        TEXT DEFAULT 'pdf',
    file_path     TEXT,
    content       TEXT,
    owner_user_id TEXT,
    created_at    TIMESTAMPTZ DEFAULT now()
);

-- 8. 异步任务
CREATE TABLE IF NOT EXISTS jobs (
    job_id     TEXT PRIMARY KEY,
    job_type   TEXT,
    status     TEXT DEFAULT 'queued',
    params     JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- bbox 空间查询示例：
-- SELECT * FROM candidate_sites
-- WHERE geom && ST_MakeEnvelope(:west, :south, :east, :north, 4326);
