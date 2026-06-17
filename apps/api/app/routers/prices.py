"""电价 API (API_SPEC §6)。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import CurrentUser, require_admin
from ..common import bad_request, ok
from ..database import get_db
from ..models import Job, PriceRecord
from ..schemas import PriceImportRequest
from ..services.analytics import price_analytics
from ..utils import parse_datetime_utc

router = APIRouter(tags=["prices"])


@router.get("/prices/day-ahead")
def day_ahead(
    bidding_zone: str = Query(...),
    from_: str = Query(..., alias="from"),
    to: str = Query(...),
    resolution: str = Query("hourly"),
    db: Session = Depends(get_db),
) -> dict:
    start = parse_datetime_utc(from_)
    end = parse_datetime_utc(to)
    if start and end and start >= end:
        raise bad_request("'from' must be earlier than 'to'")

    stmt = (
        select(PriceRecord)
        .where(PriceRecord.bidding_zone == bidding_zone)
        .order_by(PriceRecord.timestamp)
    )
    if start:
        stmt = stmt.where(PriceRecord.timestamp >= start)
    if end:
        stmt = stmt.where(PriceRecord.timestamp < end)
    rows = db.scalars(stmt).all()

    data = [
        {
            "timestamp": r.timestamp.replace(microsecond=0).isoformat() + "Z",
            "bidding_zone": r.bidding_zone,
            "price_eur_mwh": r.price_eur_mwh,
            "source": r.source,
            "data_source_type": r.data_source_type,
        }
        for r in rows
    ]
    return ok(data, meta={"count": len(data)})


@router.get("/prices/analytics")
def analytics(
    bidding_zone: str = Query(...),
    from_: str = Query(..., alias="from"),
    to: str = Query(...),
    group_by: str = Query("monthly"),
    db: Session = Depends(get_db),
) -> dict:
    if group_by not in ("daily", "monthly", "yearly"):
        raise bad_request("group_by must be one of daily|monthly|yearly")
    data = price_analytics(
        db,
        bidding_zone=bidding_zone,
        start=parse_datetime_utc(from_),
        end=parse_datetime_utc(to),
        group_by=group_by,
    )
    return ok(data)


@router.post("/prices/import")
def import_prices(
    body: PriceImportRequest,
    _: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """触发价格导入任务（演示：登记 queued 任务，实际由后台 worker 执行）。"""
    job = Job(
        job_id=f"job_{uuid.uuid4().hex[:8]}",
        job_type="price_import",
        status="queued",
        params=body.model_dump(),
    )
    db.add(job)
    db.commit()
    return ok({"job_id": job.job_id, "status": job.status})
