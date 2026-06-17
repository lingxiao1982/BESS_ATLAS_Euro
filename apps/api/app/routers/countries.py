"""国家与市场 API (API_SPEC §5)。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..common import not_found, ok
from ..database import get_db
from ..models import Country
from ..services.analytics import market_summary
from ..utils import parse_date

router = APIRouter(tags=["countries"])


def _country_summary(c: Country, include_metrics: bool) -> dict:
    base = {
        "country_code": c.country_code,
        "country_name": c.country_name,
        "bidding_zone": c.bidding_zone,
        "currency": c.currency,
        "market_operator": c.market_operator,
        "data_source_type": c.data_source_type,
    }
    if include_metrics:
        base["opportunity_score"] = c.opportunity_score
        base["score_class"] = c.score_class
    return base


@router.get("/countries")
def list_countries(
    include_metrics: bool = Query(False),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(select(Country).order_by(Country.country_code)).all()
    return ok([_country_summary(c, include_metrics) for c in rows])


@router.get("/countries/{country_code}")
def get_country(country_code: str, db: Session = Depends(get_db)) -> dict:
    c = db.get(Country, country_code.upper())
    if c is None:
        raise not_found("Country", country_code)
    return ok(
        {
            "country_code": c.country_code,
            "country_name": c.country_name,
            "bidding_zone": c.bidding_zone,
            "currency": c.currency,
            "market_operator": c.market_operator,
            "main_grid_operators": c.main_grid_operators,
            "regulatory_summary": c.regulatory_summary,
            "opportunity_score": c.opportunity_score,
            "score_class": c.score_class,
        }
    )


@router.get("/countries/{country_code}/market-summary")
def country_market_summary(
    country_code: str,
    from_date: str | None = Query(None),
    to_date: str | None = Query(None),
    db: Session = Depends(get_db),
) -> dict:
    c = db.get(Country, country_code.upper())
    if c is None:
        raise not_found("Country", country_code)
    summary = market_summary(
        db,
        country_code=c.country_code,
        bidding_zone=c.bidding_zone,
        start=parse_date(from_date),
        end=parse_date(to_date),
    )
    if summary is None:
        raise not_found("Market data for country", country_code)
    return ok(summary)
