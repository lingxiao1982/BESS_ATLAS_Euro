"""一页式场址初筛报告生成（Markdown / PDF / DOCX）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DISCLAIMER = (
    "This report is a preliminary screening output based on mock/estimated data. "
    "It is not investment advice and does not confirm grid capacity or permits."
)


@dataclass
class SiteReportData:
    """报告渲染所需的站址快照（与 ORM 解耦）。"""

    site_id: str
    site_name: str
    country_code: str
    latitude: float
    longitude: float
    area_m2: float | None
    land_use: str | None
    estimated_power_mw: float | None
    estimated_capacity_mwh: float | None
    nearest_substation_distance_km: float | None
    possible_voltage_kv: int | None
    scores: dict[str, Any] = field(default_factory=dict)
    score_class: str | None = None
    risk_level: str | None = None
    red_flags: list[str] = field(default_factory=list)
    recommended_next_actions: list[str] = field(default_factory=list)
    financials: dict[str, Any] | None = None


def _build_lines(
    site: SiteReportData,
    include_financials: bool,
    include_disclaimer: bool,
) -> list[tuple[str, str]]:
    """返回 (类型, 文本) 列表：类型为 'h1'/'h2'/'p'/'kv'。"""
    s = site.scores or {}
    lines: list[tuple[str, str]] = [
        ("h1", f"BESS Site Screening Report — {site.site_name}"),
        ("h2", "Site Overview"),
        ("kv", f"Site ID: {site.site_id}"),
        ("kv", f"Country: {site.country_code}"),
        ("kv", f"Location: {site.latitude}, {site.longitude}"),
        ("kv", f"Land use: {site.land_use}"),
        ("kv", f"Area: {site.area_m2} m²"),
        ("kv", f"Estimated power: {site.estimated_power_mw} MW"),
        ("kv", f"Estimated capacity: {site.estimated_capacity_mwh} MWh"),
        (
            "kv",
            f"Nearest substation: {site.nearest_substation_distance_km} km "
            f"@ {site.possible_voltage_kv} kV",
        ),
        ("h2", "Suitability Scores (0–100)"),
        ("kv", f"Market revenue: {s.get('market_revenue_score')}"),
        ("kv", f"Grid connection: {s.get('grid_connection_score')}"),
        ("kv", f"Land suitability: {s.get('land_suitability_score')}"),
        ("kv", f"Permitting risk: {s.get('permitting_risk_score')}"),
        ("kv", f"Community sentiment: {s.get('community_sentiment_score')}"),
        ("kv", f"Environmental: {s.get('environmental_constraint_score')}"),
        ("kv", f"TOTAL SCORE: {s.get('total_score')} ({site.score_class})"),
        ("kv", f"Risk level: {site.risk_level}"),
    ]

    if include_financials and site.financials:
        fin = site.financials
        lines += [
            ("h2", "Indicative Financials"),
            ("kv", f"Total CAPEX: €{fin.get('total_capex_eur', 0):,.0f}"),
            ("kv", f"Annual revenue (Y1): €{fin.get('annual_revenue_eur', 0):,.0f}"),
            ("kv", f"NPV: €{fin.get('npv_eur', 0):,.0f}"),
            ("kv", f"Project IRR: {fin.get('project_irr')}"),
            ("kv", f"Payback: {fin.get('payback_years')} years"),
        ]

    if site.red_flags:
        lines.append(("h2", "Red Flags"))
        lines += [("p", f"- {flag}") for flag in site.red_flags]

    if site.recommended_next_actions:
        lines.append(("h2", "Recommended Next Actions"))
        lines += [("p", f"- {action}") for action in site.recommended_next_actions]

    if include_disclaimer:
        lines += [("h2", "Disclaimer"), ("p", DISCLAIMER)]
    return lines


def render_markdown(
    site: SiteReportData,
    include_financials: bool = True,
    include_disclaimer: bool = True,
) -> str:
    """生成 Markdown 报告文本。"""
    lines = _build_lines(site, include_financials, include_disclaimer)
    out: list[str] = []
    for kind, text in lines:
        if kind == "h1":
            out.append(f"# {text}\n")
        elif kind == "h2":
            out.append(f"\n## {text}\n")
        else:
            out.append(text)
    return "\n".join(out) + "\n"


def render_pdf(
    site: SiteReportData,
    out_path: Path,
    include_financials: bool = True,
    include_disclaimer: bool = True,
) -> Path:
    """生成 PDF 报告文件。"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(out_path), pagesize=A4)
    flow = []
    for kind, text in _build_lines(site, include_financials, include_disclaimer):
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if kind == "h1":
            flow.append(Paragraph(safe, styles["Title"]))
        elif kind == "h2":
            flow.append(Spacer(1, 8))
            flow.append(Paragraph(safe, styles["Heading2"]))
        else:
            flow.append(Paragraph(safe, styles["Normal"]))
    doc.build(flow)
    return out_path


def render_docx(
    site: SiteReportData,
    out_path: Path,
    include_financials: bool = True,
    include_disclaimer: bool = True,
) -> Path:
    """生成 Word 报告文件。"""
    from docx import Document

    doc = Document()
    for kind, text in _build_lines(site, include_financials, include_disclaimer):
        if kind == "h1":
            doc.add_heading(text, level=0)
        elif kind == "h2":
            doc.add_heading(text, level=1)
        else:
            doc.add_paragraph(text)
    doc.save(str(out_path))
    return out_path
