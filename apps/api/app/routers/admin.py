"""管理 API (API_SPEC §13)。仅 admin。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth import CurrentUser, require_admin
from ..common import ok
from ..database import get_db
from ..models import CandidateSite, GridAsset, Job, PriceRecord
from ..schemas import AdminRefreshRequest

router = APIRouter(tags=["admin"])


@router.get("/admin/data-status")
def data_status(
    _: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    price_count = db.scalar(select(func.count()).select_from(PriceRecord)) or 0
    site_count = db.scalar(select(func.count()).select_from(CandidateSite)) or 0
    grid_count = db.scalar(select(func.count()).select_from(GridAsset)) or 0
    last_job = db.scalars(
        select(Job).order_by(Job.created_at.desc()).limit(1)
    ).first()
    last_price = db.scalar(select(func.max(PriceRecord.timestamp)))
    return ok(
        {
            "last_price_import_at": last_price.isoformat() + "Z"
            if last_price
            else None,
            "last_scoring_run_at": None,
            "price_record_count": price_count,
            "candidate_site_count": site_count,
            "grid_asset_count": grid_count,
            "latest_job_status": last_job.status if last_job else "none",
            "errors": [],
        }
    )


@router.post("/admin/data-refresh")
def data_refresh(
    body: AdminRefreshRequest,
    _: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    job = Job(
        job_id=f"job_{uuid.uuid4().hex[:8]}",
        job_type=body.job_type,
        status="queued",
        params=body.model_dump(),
    )
    db.add(job)
    db.commit()
    return ok({"job_id": job.job_id, "status": job.status})
