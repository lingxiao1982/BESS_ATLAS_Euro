"""报告 API (API_SPEC §12)。受保护。"""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy.orm import Session

from ..auth import CurrentUser, get_current_user
from ..common import bad_request, not_found, ok
from ..config import get_settings
from ..database import get_db
from ..models import CandidateSite, Report
from ..schemas import ReportRequest
from ..services.reporting import (
    render_docx_for_site,
    render_markdown_for_site,
    render_pdf_for_site,
)

router = APIRouter(tags=["reports"])

_FORMATS = ("pdf", "docx", "markdown")


@router.post("/reports/site-screening")
def generate_site_report(
    body: ReportRequest,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if body.format not in _FORMATS:
        raise bad_request(
            f"Unsupported format '{body.format}'", {"allowed": list(_FORMATS)}
        )
    site = db.get(CandidateSite, body.site_id)
    if site is None:
        raise not_found("Site", body.site_id)

    settings = get_settings()
    reports_dir = Path(settings.reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_id = f"report_{uuid.uuid4().hex[:8]}"

    content: str | None = None
    file_path: Path | None = None
    if body.format == "markdown":
        content = render_markdown_for_site(
            site, body.include_financials, body.include_disclaimer
        )
    elif body.format == "pdf":
        file_path = render_pdf_for_site(
            site,
            reports_dir / f"{report_id}.pdf",
            body.include_financials,
            body.include_disclaimer,
        )
    else:  # docx
        file_path = render_docx_for_site(
            site,
            reports_dir / f"{report_id}.docx",
            body.include_financials,
            body.include_disclaimer,
        )

    db.add(
        Report(
            report_id=report_id,
            site_id=site.site_id,
            format=body.format,
            file_path=str(file_path) if file_path else None,
            content=content,
            owner_user_id=user.user_id,
        )
    )
    db.commit()

    return ok(
        {
            "report_id": report_id,
            "status": "generated",
            "download_url": f"/api/reports/{report_id}/download",
            "format": body.format,
        }
    )


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.get(Report, report_id)
    if report is None or report.owner_user_id != user.user_id:
        raise not_found("Report", report_id)

    if report.format == "markdown":
        return PlainTextResponse(report.content or "", media_type="text/markdown")

    if not report.file_path or not Path(report.file_path).exists():
        raise not_found("Report file", report_id)

    media = (
        "application/pdf"
        if report.format == "pdf"
        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    filename = f"{report_id}.{report.format}"
    return FileResponse(report.file_path, media_type=media, filename=filename)
