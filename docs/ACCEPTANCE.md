# BESSAtlas Europe Acceptance Criteria

## 1. Purpose

This document defines the acceptance criteria for BESSAtlas Europe MVP v1.0.

The MVP is accepted only when the core Web-GIS platform, electricity price analytics, BESS suitability scoring, site detail analysis, revenue calculator, project pipeline, and report export functions work according to this document.

## 2. Acceptance Scope

MVP v1.0 includes:

1. User authentication.
2. European BESS opportunity map.
3. Country detail pages for Germany, Netherlands, Belgium, and Austria.
4. Day-ahead electricity price analytics.
5. Candidate site map.
6. BESS suitability score.
7. Site detail page.
8. Revenue calculator.
9. Project pipeline.
10. One-page report export.
11. Admin data status page.
12. Automated tests.

## 3. Global Acceptance Criteria

### AC-GLOBAL-001: Application Startup

**Given** the developer runs the documented startup command,  
**When** the frontend and backend services are started,  
**Then** the application must be accessible locally without manual code modification.

Acceptance evidence:

- Frontend URL opens successfully.
- Backend health check returns status OK.
- Database connection is successful.

### AC-GLOBAL-002: Environment Configuration

**Given** the project is cloned into a new environment,  
**When** the developer follows README setup instructions,  
**Then** required environment variables must be documented and example values must be provided.

Acceptance evidence:

- `.env.example` exists.
- Missing required environment variables produce clear error messages.

### AC-GLOBAL-003: Mock and Real Data Separation

**Given** the platform may use mock data during MVP,  
**When** data is shown to the user,  
**Then** the UI and API must indicate whether the data is real, estimated, mock, or user-uploaded.

Acceptance evidence:

- API response includes `data_quality` or `data_source_type`.
- UI shows data status badge.

## 4. Authentication Acceptance Criteria

### AC-AUTH-001: User Registration

**Given** a new user enters valid registration details,  
**When** the user submits the registration form,  
**Then** the system creates the account and redirects the user to the dashboard.

### AC-AUTH-002: User Login

**Given** an existing user enters valid credentials,  
**When** the user submits the login form,  
**Then** the user is authenticated and redirected to the dashboard.

### AC-AUTH-003: Protected Routes

**Given** a user is not logged in,  
**When** the user attempts to open protected pages,  
**Then** the system redirects the user to the login page.

Protected pages:

- Dashboard
- Map
- Site detail
- Revenue calculator
- Pipeline
- Report export
- Admin pages

## 5. Dashboard Acceptance Criteria

### AC-DASH-001: Dashboard Summary

**Given** a logged-in user opens the dashboard,  
**When** data is available,  
**Then** the dashboard must show:

1. Country opportunity ranking.
2. Saved projects count.
3. Top candidate sites.
4. Latest data refresh time.
5. Market volatility summary.

### AC-DASH-002: Navigation

**Given** the dashboard is displayed,  
**When** the user clicks map, country, candidate site, pipeline, or report links,  
**Then** the user must be routed to the correct page.

## 6. European Map Acceptance Criteria

### AC-MAP-001: Map Loading

**Given** the user opens the European map page,  
**When** the map loads,  
**Then** Germany, Netherlands, Belgium, and Austria must be visible.

Performance target:

- Initial map loads within 5 seconds under normal conditions.

### AC-MAP-002: Country Opportunity Score

**Given** country-level scoring data exists,  
**When** the map is displayed,  
**Then** each MVP country must have a visible opportunity score and color classification.

Required countries:

- Germany
- Netherlands
- Belgium
- Austria

### AC-MAP-003: Country Tooltip

**Given** the user hovers over or clicks a country,  
**When** tooltip is triggered,  
**Then** the tooltip must show:

1. Country name.
2. Bidding zone.
3. Average daily spread.
4. Negative price hours.
5. Volatility index.
6. BESS opportunity score.

### AC-MAP-004: Country Drill-down

**Given** the user clicks a country on the map,  
**When** country detail page exists,  
**Then** the application opens the corresponding country detail page.

## 7. Country Detail Acceptance Criteria

### AC-COUNTRY-001: Country Market Indicators

**Given** the user opens a country detail page,  
**When** data is loaded,  
**Then** the page must show:

1. Country name.
2. Bidding zone.
3. Average day-ahead price.
4. Average daily spread.
5. Monthly spread trend.
6. Negative price hours.
7. High price hours.
8. Volatility index.
9. Estimated 2h BESS revenue.
10. Estimated 4h BESS revenue.

### AC-COUNTRY-002: Regulatory Summary

**Given** the user opens a country detail page,  
**When** regulatory data exists,  
**Then** the page must show a short regulatory summary and key permitting notes.

### AC-COUNTRY-003: Grid Operator Summary

**Given** the user opens a country detail page,  
**When** grid operator data exists,  
**Then** the page must show main TSO or DSO information where available.

## 8. Electricity Price Analytics Acceptance Criteria

### AC-PRICE-001: Price Data Import

**Given** day-ahead price data is available from source or test fixture,  
**When** the import script runs,  
**Then** the system must store timestamp, bidding zone, price, currency, source, and import timestamp.

### AC-PRICE-002: Daily Spread Calculation

**Given** hourly day-ahead prices for a day,  
**When** the analytics job runs,  
**Then** the system must calculate daily spread as:

```text
daily_spread = max(hourly_price) - min(hourly_price)
```

### AC-PRICE-003: Negative Price Hours

**Given** hourly day-ahead prices,  
**When** the analytics job runs,  
**Then** the system must count all hours where price is less than 0 EUR/MWh.

### AC-PRICE-004: Volatility Index

**Given** hourly prices for a period,  
**When** the analytics job runs,  
**Then** the system must calculate a volatility index using a documented formula.

The formula must be present in code comments and documentation.

### AC-PRICE-005: Data Quality Flag

**Given** a price time series has missing hours,  
**When** analytics are calculated,  
**Then** the system must flag incomplete data rather than silently treating missing values as zero.

## 9. Candidate Site Map Acceptance Criteria

### AC-SITE-MAP-001: Candidate Site Display

**Given** candidate site data exists,  
**When** the user opens the candidate site map,  
**Then** the map must show candidate BESS sites as markers or polygons.

### AC-SITE-MAP-002: Site Filters

**Given** candidate sites are loaded,  
**When** the user applies filters,  
**Then** the map and list must update accordingly.

Required filters:

1. Country.
2. Minimum total score.
3. Minimum estimated IRR.
4. Project power range.
5. Storage duration.
6. Distance to substation.
7. Land use type.
8. Environmental restriction flag.

### AC-SITE-MAP-003: Site List Synchronization

**Given** the map and site list are displayed,  
**When** a user selects a marker,  
**Then** the corresponding site list item must be highlighted.

### AC-SITE-MAP-004: Site Detail Navigation

**Given** a candidate site is visible,  
**When** the user clicks the site detail button,  
**Then** the system opens the site detail page.

## 10. BESS Suitability Score Acceptance Criteria

### AC-SCORE-001: Score Components

**Given** a candidate site exists,  
**When** the site is evaluated,  
**Then** the system must calculate six component scores:

1. Market Revenue Score
2. Grid Connection Score
3. Land Suitability Score
4. Permitting Risk Score
5. Community Sentiment Score
6. Environmental Constraint Score

Each component score must be between 0 and 100.

### AC-SCORE-002: Total Score Formula

**Given** all six component scores are available,  
**When** total score is calculated,  
**Then** the system must use:

```text
total_score =
0.25 * market_revenue_score
+ 0.25 * grid_connection_score
+ 0.15 * land_suitability_score
+ 0.15 * permitting_risk_score
+ 0.10 * community_sentiment_score
+ 0.10 * environmental_constraint_score
```

### AC-SCORE-003: Score Explanation

**Given** a user opens a site detail page,  
**When** score data is displayed,  
**Then** each component score must include a human-readable explanation.

### AC-SCORE-004: Missing Data Handling

**Given** one or more inputs are missing,  
**When** score is calculated,  
**Then** the system must:

1. Use documented fallback logic, or
2. Mark the score as incomplete.

The system must not hide missing data.

## 11. Site Detail Acceptance Criteria

### AC-SITE-001: Site Summary

**Given** the user opens a site detail page,  
**When** the site exists,  
**Then** the page must show:

1. Site ID or name.
2. Country.
3. Coordinates.
4. Land area.
5. Estimated project power.
6. Estimated project capacity.
7. Nearest substation distance.
8. Possible voltage level.
9. Total score.
10. Key red flags.

### AC-SITE-002: Risk Summary

**Given** a site has risk data,  
**When** the site detail page loads,  
**Then** the page must show risk ratings for:

1. Grid risk.
2. Land risk.
3. Permitting risk.
4. Community risk.
5. Environmental risk.
6. Revenue risk.

### AC-SITE-003: Recommended Next Actions

**Given** the site has been evaluated,  
**When** the site detail page loads,  
**Then** the system must show at least three recommended next actions.

Examples:

- Contact DSO for grid pre-check.
- Conduct land ownership verification.
- Review local permitting route.
- Conduct fire safety pre-consultation.
- Run detailed revenue backtest.

## 12. Revenue Calculator Acceptance Criteria

### AC-REV-001: Input Validation

**Given** the user enters financial assumptions,  
**When** invalid values are entered,  
**Then** the system must show validation errors.

Examples:

- Power must be greater than zero.
- Capacity must be greater than zero.
- RTE must be between 0 and 100%.
- Debt ratio must be between 0 and 100%.

### AC-REV-002: Financial Outputs

**Given** valid assumptions are submitted,  
**When** the calculator runs,  
**Then** the system must output:

1. Annual revenue.
2. EBITDA.
3. NPV.
4. Project IRR.
5. Equity IRR.
6. Payback period.
7. Simplified DSCR.

### AC-REV-003: 2h and 4h Comparison

**Given** the user enters project power,  
**When** comparison mode is enabled,  
**Then** the system must compare 2h and 4h BESS assumptions.

### AC-REV-004: Revenue Disclaimer

**Given** revenue outputs are displayed,  
**When** the user views the results,  
**Then** the system must show that revenue outputs are preliminary screening estimates and not investment advice.

## 13. Project Pipeline Acceptance Criteria

### AC-PIPE-001: Save Site to Pipeline

**Given** the user is viewing a candidate site,  
**When** the user clicks save to pipeline,  
**Then** the site must appear in the project pipeline.

### AC-PIPE-002: Pipeline Stages

**Given** a saved project exists,  
**When** the pipeline page is opened,  
**Then** the project must be assignable to one of the following stages:

1. Screening
2. Land Contact
3. Grid Pre-check
4. Permitting
5. Financial Model
6. IC Review
7. SPA / Acquisition
8. EPC Tender
9. Financing
10. Ready-to-build
11. COD

### AC-PIPE-003: Update Project Stage

**Given** a project exists in the pipeline,  
**When** the user updates its stage,  
**Then** the new stage must be saved and visible after page refresh.

### AC-PIPE-004: Project Metadata

**Given** a project exists,  
**When** the project card is displayed,  
**Then** it must show:

1. Project name.
2. Country.
3. MW/MWh.
4. Score.
5. Estimated IRR.
6. Risk level.
7. Owner.
8. Next action.

## 14. Report Export Acceptance Criteria

### AC-REPORT-001: Generate Site Screening Report

**Given** a site has scoring and financial data,  
**When** the user clicks generate report,  
**Then** the system must generate a one-page site screening report.

Required report sections:

1. Site summary.
2. Market opportunity.
3. Grid connection summary.
4. Land and permitting summary.
5. Environmental and community risks.
6. Preliminary financial results.
7. Red flags.
8. Recommended next steps.
9. Disclaimer.

### AC-REPORT-002: Export Format

**Given** a report is generated,  
**When** the user exports the report,  
**Then** PDF export must be available.

Markdown export must be available for testing and internal review.

### AC-REPORT-003: Data Source Traceability

**Given** a report is generated,  
**When** data source metadata exists,  
**Then** the report must include source names and data timestamps.

## 15. Admin Acceptance Criteria

### AC-ADMIN-001: Data Refresh Status

**Given** an admin user opens the admin data page,  
**When** data jobs exist,  
**Then** the page must show:

1. Last price data import time.
2. Last scoring run time.
3. Number of candidate sites.
4. Number of price records.
5. Error status, if any.

### AC-ADMIN-002: Manual Data Refresh

**Given** an admin user clicks refresh data,  
**When** the refresh job starts,  
**Then** the system must show job status.

For MVP, a mock refresh job is acceptable if clearly labeled.

## 16. API Acceptance Criteria

### AC-API-001: Health Check

`GET /api/health` must return:

```json
{
  "status": "ok"
}
```

### AC-API-002: JSON Response

All API endpoints must return JSON responses.

### AC-API-003: Error Format

All API errors must follow this format:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "details": {}
  }
}
```

### AC-API-004: API Documentation

OpenAPI or equivalent API documentation must be available for backend endpoints.

## 17. Test Acceptance Criteria

### AC-TEST-001: Backend Tests

Backend tests must cover:

1. Health check.
2. Country API.
3. Price analytics API.
4. Site API.
5. Scoring API.
6. Revenue calculator API.
7. Pipeline API.

### AC-TEST-002: Scoring Engine Tests

Scoring engine tests must verify:

1. Component scores are between 0 and 100.
2. Total score uses correct weights.
3. Missing data behavior is deterministic.
4. Score explanations are generated.

### AC-TEST-003: Revenue Engine Tests

Revenue engine tests must verify:

1. Valid input produces all required outputs.
2. Invalid input raises validation errors.
3. NPV and IRR functions return deterministic results for fixed assumptions.
4. 2h and 4h comparison works.

### AC-TEST-004: Frontend Tests

Frontend tests must verify:

1. Landing page renders.
2. Login page renders.
3. Dashboard renders.
4. Map page renders with mock data.
5. Site detail page renders.
6. Revenue calculator validates inputs.
7. Pipeline page renders.

## 18. Performance Acceptance Criteria

| Function | Target |
|---|---:|
| Frontend initial load | Less than 5 seconds |
| Cached site detail load | Less than 3 seconds |
| Country API response | Less than 1 second |
| Site list API response | Less than 2 seconds for 1,000 sites |
| Revenue calculation | Less than 1 second |
| Score calculation for one site | Less than 1 second |

## 19. Security Acceptance Criteria

1. Protected API endpoints require authentication.
2. Users cannot access projects owned by other users unless shared.
3. Admin endpoints require admin role.
4. Secrets must not be committed to Git.
5. API tokens must be loaded from environment variables.
6. User input must be validated.
7. File export endpoints must not expose arbitrary file paths.

## 20. Final MVP Acceptance Checklist

MVP v1.0 can be accepted only if all items below are complete:

- [ ] Application starts locally.
- [ ] Authentication works.
- [ ] Dashboard works.
- [ ] European map shows four MVP countries.
- [ ] Country pages show market indicators.
- [ ] Price analytics are calculated.
- [ ] Candidate sites are visible on map.
- [ ] Site filters work.
- [ ] Site detail page works.
- [ ] Six score components and total score are visible.
- [ ] Revenue calculator works.
- [ ] Project can be saved to pipeline.
- [ ] Pipeline stages can be updated.
- [ ] One-page report can be exported.
- [ ] Admin data status page works.
- [ ] Backend tests pass.
- [ ] Scoring engine tests pass.
- [ ] Revenue engine tests pass.
- [ ] Frontend tests pass.
- [ ] README setup guide is complete.
- [ ] Final Delivery Report is produced by each agent.
