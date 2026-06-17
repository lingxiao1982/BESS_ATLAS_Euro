"""Markdown 报告渲染单测。"""

from __future__ import annotations

from bessatlas_reports import DISCLAIMER, SiteReportData, render_markdown


def _sample_site() -> SiteReportData:
    return SiteReportData(
        site_id="DE-SITE-001",
        site_name="North Rhine BESS Site 1",
        country_code="DE",
        latitude=51.2,
        longitude=7.4,
        area_m2=42000.0,
        land_use="industrial",
        estimated_power_mw=50.0,
        estimated_capacity_mwh=100.0,
        nearest_substation_distance_km=2.5,
        possible_voltage_kv=220,
        scores={
            "market_revenue_score": 78.5,
            "grid_connection_score": 82.0,
            "land_suitability_score": 75.0,
            "permitting_risk_score": 70.0,
            "community_sentiment_score": 65.0,
            "environmental_constraint_score": 90.0,
            "total_score": 76.2,
        },
        score_class="B",
        risk_level="medium",
        red_flags=["Grid capacity not confirmed"],
        recommended_next_actions=[
            "Contact DSO for grid pre-check",
            "Verify land ownership",
        ],
        financials={
            "total_capex_eur": 35000000,
            "annual_revenue_eur": 4250000,
            "npv_eur": 1200000,
            "project_irr": 0.12,
            "payback_years": 8.5,
        },
    )


def test_markdown_contains_required_sections() -> None:
    md = render_markdown(_sample_site())
    for section in (
        "BESS Site Screening Report",
        "Site Overview",
        "Suitability Scores",
        "Indicative Financials",
        "Red Flags",
        "Recommended Next Actions",
        "Disclaimer",
    ):
        assert section in md


def test_markdown_disclaimer_text() -> None:
    md = render_markdown(_sample_site(), include_disclaimer=True)
    assert DISCLAIMER in md


def test_markdown_without_financials() -> None:
    md = render_markdown(_sample_site(), include_financials=False)
    assert "Indicative Financials" not in md
