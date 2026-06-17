"""SQLAlchemy ORM 模型。

字段命名与 docs/API_SPEC.md / docs/DATA_DICTIONARY.md 对齐（snake_case）。
几何列使用 GeoAlchemy2 ``Geometry``（PostGIS 生产 / SQLite WKB 开发测试）。
Schema 变更仅通过 ``database/migrations``（Alembic）应用，不在运行时 ``create_all``。
"""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .geo_columns import geospatial_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Country(Base):
    __tablename__ = "countries"

    country_code: Mapped[str] = mapped_column(String(2), primary_key=True)
    country_name: Mapped[str] = mapped_column(String, nullable=False)
    bidding_zone: Mapped[str] = mapped_column(String, nullable=False)
    bidding_zone_eic: Mapped[str | None] = mapped_column(String)
    currency: Mapped[str] = mapped_column(String(3), default="EUR")
    market_operator: Mapped[str | None] = mapped_column(String)
    main_grid_operators: Mapped[list] = mapped_column(JSON, default=list)
    regulatory_summary: Mapped[str | None] = mapped_column(Text)
    opportunity_score: Mapped[float | None] = mapped_column(Float)
    score_class: Mapped[str | None] = mapped_column(String(1))
    centroid: Mapped[object | None] = geospatial_column("POINT")
    bbox: Mapped[list | None] = mapped_column(JSON)
    data_source_type: Mapped[str] = mapped_column(String, default="estimated")


class PriceRecord(Base):
    __tablename__ = "price_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    country_code: Mapped[str] = mapped_column(String(2), index=True)
    bidding_zone: Mapped[str] = mapped_column(String, nullable=False, index=True)
    market_type: Mapped[str] = mapped_column(String, default="day_ahead")
    price_eur_mwh: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str | None] = mapped_column(String)
    data_source_type: Mapped[str] = mapped_column(String, default="mock")


class CandidateSite(Base):
    __tablename__ = "candidate_sites"

    site_id: Mapped[str] = mapped_column(String, primary_key=True)
    site_name: Mapped[str] = mapped_column(String, nullable=False)
    country_code: Mapped[str] = mapped_column(
        String(2), ForeignKey("countries.country_code"), index=True
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[object | None] = geospatial_column("GEOMETRY")
    area_m2: Mapped[float | None] = mapped_column(Float)
    land_use: Mapped[str | None] = mapped_column(String)
    estimated_power_mw: Mapped[float | None] = mapped_column(Float)
    estimated_capacity_mwh: Mapped[float | None] = mapped_column(Float)
    nearest_substation_distance_km: Mapped[float | None] = mapped_column(Float)
    possible_voltage_kv: Mapped[int | None] = mapped_column(Integer)
    nearest_substation: Mapped[dict | None] = mapped_column(JSON)
    scores: Mapped[dict] = mapped_column(JSON, nullable=False)
    total_score: Mapped[float] = mapped_column(Float, index=True)
    score_class: Mapped[str | None] = mapped_column(String(1))
    estimated_project_irr: Mapped[float | None] = mapped_column(Float)
    risk_level: Mapped[str | None] = mapped_column(String)
    risk_summary: Mapped[dict | None] = mapped_column(JSON)
    red_flags: Mapped[list | None] = mapped_column(JSON)
    recommended_next_actions: Mapped[list | None] = mapped_column(JSON)
    data_source_type: Mapped[str] = mapped_column(String, default="mock")


class GridAsset(Base):
    __tablename__ = "grid_assets"

    asset_id: Mapped[str] = mapped_column(String, primary_key=True)
    asset_type: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str | None] = mapped_column(String)
    country_code: Mapped[str] = mapped_column(String(2), index=True)
    voltage_kv: Mapped[int | None] = mapped_column(Integer)
    operator: Mapped[str | None] = mapped_column(String)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    geom: Mapped[object | None] = geospatial_column("GEOMETRY")
    source: Mapped[str | None] = mapped_column(String)
    data_source_type: Mapped[str] = mapped_column(String, default="estimated")
    data_quality: Mapped[str] = mapped_column(String, default="partial")


class PipelineProject(Base):
    __tablename__ = "pipeline_projects"

    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    site_id: Mapped[str | None] = mapped_column(String, index=True)
    project_name: Mapped[str] = mapped_column(String, nullable=False)
    country_code: Mapped[str | None] = mapped_column(String(2), index=True)
    power_mw: Mapped[float | None] = mapped_column(Float)
    capacity_mwh: Mapped[float | None] = mapped_column(Float)
    stage: Mapped[str] = mapped_column(String, nullable=False)
    total_score: Mapped[float | None] = mapped_column(Float)
    estimated_irr: Mapped[float | None] = mapped_column(Float)
    risk_level: Mapped[str | None] = mapped_column(String)
    owner_user_id: Mapped[str] = mapped_column(String, index=True)
    organization_id: Mapped[str | None] = mapped_column(String, index=True)
    next_action: Mapped[str | None] = mapped_column(String)
    due_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow
    )


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True)
    name: Mapped[str | None] = mapped_column(String)
    role: Mapped[str] = mapped_column(String, default="free")
    organization_id: Mapped[str | None] = mapped_column(String, index=True)


class Report(Base):
    __tablename__ = "reports"

    report_id: Mapped[str] = mapped_column(String, primary_key=True)
    site_id: Mapped[str | None] = mapped_column(String)
    project_id: Mapped[str | None] = mapped_column(String)
    format: Mapped[str] = mapped_column(String, default="pdf")
    file_path: Mapped[str | None] = mapped_column(String)
    content: Mapped[str | None] = mapped_column(Text)
    owner_user_id: Mapped[str | None] = mapped_column(String, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Job(Base):
    __tablename__ = "jobs"

    job_id: Mapped[str] = mapped_column(String, primary_key=True)
    job_type: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="queued")
    params: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
