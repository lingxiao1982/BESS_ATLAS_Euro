"""reporting 服务 — 薄封装，调用 ``bessatlas_reports`` 包。"""

from __future__ import annotations

from pathlib import Path

from bessatlas_reports import SiteReportData, render_docx, render_markdown, render_pdf

from ..models import CandidateSite
from .financial import RevenueInput, calculate

__all__ = [
    "SiteReportData",
    "render_docx",
    "render_markdown",
    "render_pdf",
    "site_to_report_data",
]


def site_to_report_data(
    site: CandidateSite,
    include_financials: bool,
) -> SiteReportData:
    """将 ORM 站址转为报告 DTO。"""
    financials = None
    if include_financials:
        financials = calculate(
            RevenueInput(
                country_code=site.country_code,
                power_mw=site.estimated_power_mw or 10.0,
                capacity_mwh=site.estimated_capacity_mwh or 20.0,
            )
        )
    return SiteReportData(
        site_id=site.site_id,
        site_name=site.site_name,
        country_code=site.country_code,
        latitude=site.latitude,
        longitude=site.longitude,
        area_m2=site.area_m2,
        land_use=site.land_use,
        estimated_power_mw=site.estimated_power_mw,
        estimated_capacity_mwh=site.estimated_capacity_mwh,
        nearest_substation_distance_km=site.nearest_substation_distance_km,
        possible_voltage_kv=site.possible_voltage_kv,
        scores=site.scores or {},
        score_class=site.score_class,
        risk_level=site.risk_level,
        red_flags=list(site.red_flags or []),
        recommended_next_actions=list(site.recommended_next_actions or []),
        financials=financials,
    )


def render_markdown_for_site(
    site: CandidateSite,
    include_financials: bool,
    include_disclaimer: bool,
) -> str:
    return render_markdown(
        site_to_report_data(site, include_financials),
        include_financials,
        include_disclaimer,
    )


def render_pdf_for_site(
    site: CandidateSite,
    out_path: Path,
    include_financials: bool,
    include_disclaimer: bool,
) -> Path:
    return render_pdf(
        site_to_report_data(site, include_financials),
        out_path,
        include_financials,
        include_disclaimer,
    )


def render_docx_for_site(
    site: CandidateSite,
    out_path: Path,
    include_financials: bool,
    include_disclaimer: bool,
) -> Path:
    return render_docx(
        site_to_report_data(site, include_financials),
        out_path,
        include_financials,
        include_disclaimer,
    )
