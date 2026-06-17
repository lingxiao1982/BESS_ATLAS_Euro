"""项目 pipeline API (API_SPEC §11)。全部受保护，按用户/组织隔离。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..auth import CurrentUser, get_current_user
from ..common import PIPELINE_STAGES, bad_request, not_found, ok
from ..database import get_db
from ..models import CandidateSite, PipelineProject
from ..schemas import PipelineCreateRequest, PipelineUpdateRequest
from ..utils import parse_date

router = APIRouter(tags=["pipeline"])


def _visible_filter(user: CurrentUser):
    """可见性：本人或同组织的项目。"""
    conds = [PipelineProject.owner_user_id == user.user_id]
    if user.organization_id:
        conds.append(PipelineProject.organization_id == user.organization_id)
    return or_(*conds)


def _to_dict(p: PipelineProject) -> dict:
    return {
        "project_id": p.project_id,
        "site_id": p.site_id,
        "project_name": p.project_name,
        "country_code": p.country_code,
        "power_mw": p.power_mw,
        "capacity_mwh": p.capacity_mwh,
        "stage": p.stage,
        "total_score": p.total_score,
        "estimated_irr": p.estimated_irr,
        "risk_level": p.risk_level,
        "owner_user_id": p.owner_user_id,
        "next_action": p.next_action,
        "due_date": p.due_date.isoformat() if p.due_date else None,
        "notes": p.notes,
        "created_at": p.created_at.replace(microsecond=0).isoformat() + "Z"
        if p.created_at
        else None,
        "updated_at": p.updated_at.replace(microsecond=0).isoformat() + "Z"
        if p.updated_at
        else None,
    }


def _validate_stage(stage: str) -> None:
    if stage not in PIPELINE_STAGES:
        raise bad_request(
            f"Invalid stage '{stage}'", {"allowed": list(PIPELINE_STAGES)}
        )


@router.get("/pipeline/projects")
def list_projects(
    stage: str | None = Query(None),
    country_code: str | None = Query(None),
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    stmt = select(PipelineProject).where(_visible_filter(user))
    if stage:
        stmt = stmt.where(PipelineProject.stage == stage)
    if country_code:
        stmt = stmt.where(PipelineProject.country_code == country_code.upper())
    stmt = stmt.order_by(PipelineProject.created_at.desc())
    rows = db.scalars(stmt).all()
    return ok([_to_dict(p) for p in rows])


@router.post("/pipeline/projects")
def create_project(
    body: PipelineCreateRequest,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _validate_stage(body.stage)

    country_code = None
    power = body.power_mw
    capacity = body.capacity_mwh
    total_score = None
    est_irr = None
    risk = None
    if body.site_id:
        site = db.get(CandidateSite, body.site_id)
        if site is None:
            raise not_found("Site", body.site_id)
        country_code = site.country_code
        power = power if power is not None else site.estimated_power_mw
        capacity = capacity if capacity is not None else site.estimated_capacity_mwh
        total_score = site.total_score
        est_irr = site.estimated_project_irr
        risk = site.risk_level

    project = PipelineProject(
        project_id=f"proj_{uuid.uuid4().hex[:8]}",
        site_id=body.site_id,
        project_name=body.project_name,
        country_code=country_code,
        power_mw=power,
        capacity_mwh=capacity,
        stage=body.stage,
        total_score=total_score,
        estimated_irr=est_irr,
        risk_level=risk,
        owner_user_id=user.user_id,
        organization_id=user.organization_id,
        next_action=body.next_action,
        due_date=parse_date(body.due_date),
        notes=body.notes,
    )
    db.add(project)
    db.commit()
    return ok({"project_id": project.project_id, "status": "created"})


def _get_owned(db: Session, project_id: str, user: CurrentUser) -> PipelineProject:
    p = db.get(PipelineProject, project_id)
    if p is None:
        raise not_found("Project", project_id)
    # 仅本人或同组织可访问。
    if p.owner_user_id != user.user_id and (
        not user.organization_id or p.organization_id != user.organization_id
    ):
        raise not_found("Project", project_id)
    return p


@router.get("/pipeline/projects/{project_id}")
def get_project(
    project_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return ok(_to_dict(_get_owned(db, project_id, user)))


@router.patch("/pipeline/projects/{project_id}")
def update_project(
    project_id: str,
    body: PipelineUpdateRequest,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    p = _get_owned(db, project_id, user)
    if body.stage is not None:
        _validate_stage(body.stage)
        p.stage = body.stage
    if body.next_action is not None:
        p.next_action = body.next_action
    if body.due_date is not None:
        p.due_date = parse_date(body.due_date)
    if body.notes is not None:
        p.notes = body.notes
    if body.project_name is not None:
        p.project_name = body.project_name
    db.commit()
    return ok({"project_id": p.project_id, "status": "updated"})


@router.delete("/pipeline/projects/{project_id}")
def delete_project(
    project_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    p = _get_owned(db, project_id, user)
    db.delete(p)
    db.commit()
    return ok({"project_id": project_id, "status": "deleted"})
