"""initial schema from ORM metadata

Revision ID: 0001_initial_postgis
Revises:
Create Date: 2026-06-17
"""

from __future__ import annotations

import sys
from pathlib import Path

from alembic import op
from sqlalchemy.engine import Connection

revision = "0001_initial_postgis"
down_revision = None
branch_labels = None
depends_on = None

_REPO_ROOT = Path(__file__).resolve().parents[3]
_API_ROOT = _REPO_ROOT / "apps" / "api"
if str(_API_ROOT) not in sys.path:
    sys.path.insert(0, str(_API_ROOT))


def _load_metadata():
    from app.database import Base
    from app import models  # noqa: F401

    return Base.metadata


def upgrade() -> None:
    bind: Connection = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    metadata = _load_metadata()
    metadata.create_all(bind)
    if bind.dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_sites_geom "
            "ON candidate_sites USING GIST (geom)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_grid_geom "
            "ON grid_assets USING GIST (geom)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_countries_centroid "
            "ON countries USING GIST (centroid)"
        )


def downgrade() -> None:
    bind: Connection = op.get_bind()
    metadata = _load_metadata()
    metadata.drop_all(bind)
