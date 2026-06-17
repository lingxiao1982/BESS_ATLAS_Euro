# BESSAtlas Europe API Specification

## 1. Overview

This document defines the REST API specification for BESSAtlas Europe MVP v1.0.

The backend should expose JSON APIs for:

1. Authentication and user profile.
2. Countries and market indicators.
3. Electricity price analytics.
4. Candidate BESS sites.
5. BESS suitability scoring.
6. Revenue calculation.
7. Project pipeline.
8. Report generation.
9. Admin data status.

Recommended backend framework:

- FastAPI

Base URL for local development:

```text
http://localhost:8000/api
```

## 2. Common API Rules

### 2.1 Response Format

All successful API responses must return JSON.

Typical response:

```json
{
  "data": {},
  "meta": {}
}
```

### 2.2 Error Format

All errors must use:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "details": {}
  }
}
```

### 2.3 Authentication

Protected endpoints require bearer token authentication.

Header:

```text
Authorization: Bearer <token>
```

### 2.4 Pagination

List endpoints should support:

```text
?page=1&page_size=50
```

Pagination response meta:

```json
{
  "meta": {
    "page": 1,
    "page_size": 50,
    "total": 1000
  }
}
```

### 2.5 Data Quality Fields

Any endpoint returning analytical data should include source and quality fields where applicable:

```json
{
  "source": "ENTSO-E",
  "source_timestamp": "2026-06-15T00:00:00Z",
  "data_source_type": "real",
  "data_quality": "complete"
}
```

Allowed `data_source_type` values:

- real
- estimated
- mock
- user_uploaded

Allowed `data_quality` values:

- complete
- partial
- missing
- estimated
- unknown

## 3. Health API

### 3.1 GET /api/health

Returns backend health status.

Response:

```json
{
  "data": {
    "status": "ok",
    "service": "bessatlas-api",
    "version": "0.1.0"
  }
}
```

## 4. Auth and User API

Auth may be implemented using Supabase Auth, Auth.js, or backend JWT. If using external auth, backend must still provide user profile endpoints.

### 4.1 GET /api/me

Protected.

Returns current user profile.

Response:

```json
{
  "data": {
    "user_id": "user_001",
    "email": "user@example.com",
    "name": "Demo User",
    "role": "pro",
    "organization_id": "org_001"
  }
}
```

## 5. Countries API

### 5.1 GET /api/countries

Returns all supported countries.

Query parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| include_metrics | boolean | no | Include market and opportunity summary |

Response:

```json
{
  "data": [
    {
      "country_code": "DE",
      "country_name": "Germany",
      "bidding_zone": "DE-LU",
      "currency": "EUR",
      "market_operator": "EPEX SPOT",
      "opportunity_score": 84.5,
      "score_class": "A",
      "data_source_type": "estimated"
    }
  ]
}
```

### 5.2 GET /api/countries/{country_code}

Returns country detail.

Path parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| country_code | string | yes | ISO country code, for example DE |

Response:

```json
{
  "data": {
    "country_code": "DE",
    "country_name": "Germany",
    "bidding_zone": "DE-LU",
    "currency": "EUR",
    "market_operator": "EPEX SPOT",
    "main_grid_operators": ["50Hertz", "TenneT", "Amprion", "TransnetBW"],
    "regulatory_summary": "Early-stage BESS permitting depends on federal state, local land use, fire safety, noise and grid connection route.",
    "opportunity_score": 84.5,
    "score_class": "A"
  }
}
```

### 5.3 GET /api/countries/{country_code}/market-summary

Returns country-level market indicators.

Query parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| from_date | string | no | YYYY-MM-DD |
| to_date | string | no | YYYY-MM-DD |

Response:

```json
{
  "data": {
    "country_code": "DE",
    "bidding_zone": "DE-LU",
    "period_start": "2025-01-01",
    "period_end": "2025-12-31",
    "average_price_eur_mwh": 82.5,
    "average_daily_spread_eur_mwh": 95.4,
    "negative_price_hours": 450,
    "high_price_hours": 380,
    "volatility_index": 76.2,
    "estimated_2h_revenue_eur_mw_year": 85000,
    "estimated_4h_revenue_eur_mw_year": 125000,
    "source": "ENTSO-E",
    "data_source_type": "real",
    "data_quality": "partial"
  }
}
```

## 6. Price API

### 6.1 GET /api/prices/day-ahead

Returns day-ahead price time series.

Query parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| bidding_zone | string | yes | Example: DE-LU |
| from | string | yes | ISO datetime or date |
| to | string | yes | ISO datetime or date |
| resolution | string | no | hourly, daily, monthly |

Response:

```json
{
  "data": [
    {
      "timestamp": "2025-01-01T00:00:00Z",
      "bidding_zone": "DE-LU",
      "price_eur_mwh": 75.4,
      "source": "ENTSO-E",
      "data_source_type": "real"
    }
  ],
  "meta": {
    "count": 1
  }
}
```

### 6.2 GET /api/prices/analytics

Returns calculated price analytics.

Query parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| bidding_zone | string | yes | Example: DE-LU |
| from | string | yes | YYYY-MM-DD |
| to | string | yes | YYYY-MM-DD |
| group_by | string | no | daily, monthly, yearly |

Response:

```json
{
  "data": [
    {
      "period": "2025-01",
      "bidding_zone": "DE-LU",
      "average_price_eur_mwh": 80.2,
      "max_price_eur_mwh": 220.5,
      "min_price_eur_mwh": -25.1,
      "average_daily_spread_eur_mwh": 98.3,
      "negative_price_hours": 32,
      "high_price_hours": 41,
      "volatility_index": 72.5,
      "missing_hours": 0,
      "data_quality": "complete"
    }
  ]
}
```

### 6.3 POST /api/prices/import

Admin only.

Triggers price import from configured source or uploaded file.

Request:

```json
{
  "source": "ENTSO-E",
  "bidding_zone": "DE-LU",
  "from_date": "2025-01-01",
  "to_date": "2025-12-31"
}
```

Response:

```json
{
  "data": {
    "job_id": "job_001",
    "status": "queued"
  }
}
```

## 7. Candidate Sites API

### 7.1 GET /api/sites

Returns candidate BESS sites.

Query parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| country_code | string | no | DE, NL, BE, AT |
| min_score | number | no | Minimum total score |
| min_irr | number | no | Minimum estimated IRR |
| min_power_mw | number | no | Minimum project power |
| max_power_mw | number | no | Maximum project power |
| duration_h | number | no | Storage duration |
| max_substation_distance_km | number | no | Distance filter |
| land_use | string | no | industrial, agricultural, brownfield |
| exclude_environmental_restricted | boolean | no | Exclude restricted sites |
| page | integer | no | Page number |
| page_size | integer | no | Page size |

Response:

```json
{
  "data": [
    {
      "site_id": "site_001",
      "site_name": "DE Candidate Site 001",
      "country_code": "DE",
      "latitude": 53.5,
      "longitude": 13.9,
      "area_m2": 42000,
      "land_use": "industrial",
      "estimated_power_mw": 50,
      "estimated_capacity_mwh": 100,
      "nearest_substation_distance_km": 1.8,
      "possible_voltage_kv": 110,
      "total_score": 82.3,
      "estimated_project_irr": 0.098,
      "risk_level": "medium",
      "data_source_type": "mock"
    }
  ],
  "meta": {
    "page": 1,
    "page_size": 50,
    "total": 100
  }
}
```

### 7.2 GET /api/sites/{site_id}

Returns site detail.

Response:

```json
{
  "data": {
    "site_id": "site_001",
    "site_name": "DE Candidate Site 001",
    "country_code": "DE",
    "latitude": 53.5,
    "longitude": 13.9,
    "geometry": {
      "type": "Point",
      "coordinates": [13.9, 53.5]
    },
    "area_m2": 42000,
    "land_use": "industrial",
    "estimated_power_mw": 50,
    "estimated_capacity_mwh": 100,
    "nearest_substation": {
      "asset_id": "sub_001",
      "name": "Mock 110kV Substation",
      "distance_km": 1.8,
      "voltage_kv": 110
    },
    "scores": {
      "market_revenue_score": 88,
      "grid_connection_score": 76,
      "land_suitability_score": 82,
      "permitting_risk_score": 70,
      "community_sentiment_score": 65,
      "environmental_constraint_score": 90,
      "total_score": 80.7
    },
    "risk_summary": {
      "grid_risk": "medium",
      "land_risk": "low",
      "permitting_risk": "medium",
      "community_risk": "medium",
      "environmental_risk": "low",
      "revenue_risk": "medium"
    },
    "red_flags": [
      "Grid capacity not confirmed",
      "Community sentiment data is estimated"
    ],
    "recommended_next_actions": [
      "Contact DSO for grid pre-check",
      "Verify land ownership",
      "Run detailed revenue backtest"
    ],
    "data_source_type": "mock"
  }
}
```

### 7.3 POST /api/sites/evaluate

Evaluates a new or existing candidate site.

Request:

```json
{
  "country_code": "DE",
  "latitude": 53.5,
  "longitude": 13.9,
  "area_m2": 42000,
  "land_use": "industrial",
  "target_power_mw": 50,
  "target_capacity_mwh": 100
}
```

Response:

```json
{
  "data": {
    "scores": {
      "market_revenue_score": 88,
      "grid_connection_score": 76,
      "land_suitability_score": 82,
      "permitting_risk_score": 70,
      "community_sentiment_score": 65,
      "environmental_constraint_score": 90,
      "total_score": 80.7
    },
    "score_explanations": {
      "market_revenue_score": "High volatility and negative price hours support storage arbitrage.",
      "grid_connection_score": "Nearest 110kV substation is within 2 km, but capacity is not confirmed."
    }
  }
}
```

## 8. Grid Assets API

### 8.1 GET /api/grid-assets

Returns substations and power lines for map display.

Query parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| country_code | string | no | DE, NL, BE, AT |
| asset_type | string | no | substation, line, transformer |
| min_voltage_kv | number | no | Minimum voltage |
| bbox | string | no | minLon,minLat,maxLon,maxLat |

Response:

```json
{
  "data": [
    {
      "asset_id": "sub_001",
      "asset_type": "substation",
      "name": "Mock 110kV Substation",
      "country_code": "DE",
      "voltage_kv": 110,
      "operator": "Unknown",
      "geometry": {
        "type": "Point",
        "coordinates": [13.9, 53.5]
      },
      "source": "OpenStreetMap",
      "data_source_type": "estimated",
      "data_quality": "partial"
    }
  ]
}
```

## 9. Scoring API

### 9.1 POST /api/scoring/site

Calculates BESS suitability score.

Request:

```json
{
  "site_id": "site_001",
  "inputs": {
    "country_code": "DE",
    "bidding_zone": "DE-LU",
    "average_daily_spread_eur_mwh": 95.4,
    "negative_price_hours": 450,
    "nearest_substation_distance_km": 1.8,
    "possible_voltage_kv": 110,
    "area_m2": 42000,
    "land_use": "industrial",
    "environmental_restriction": false,
    "community_sentiment_index": 0.2
  }
}
```

Response:

```json
{
  "data": {
    "site_id": "site_001",
    "scores": {
      "market_revenue_score": 88,
      "grid_connection_score": 76,
      "land_suitability_score": 82,
      "permitting_risk_score": 70,
      "community_sentiment_score": 65,
      "environmental_constraint_score": 90,
      "total_score": 80.7
    },
    "weights": {
      "market_revenue_score": 0.25,
      "grid_connection_score": 0.25,
      "land_suitability_score": 0.15,
      "permitting_risk_score": 0.15,
      "community_sentiment_score": 0.10,
      "environmental_constraint_score": 0.10
    },
    "explanations": [
      "Market score is high due to high average daily spread.",
      "Grid score is medium because substation is close but capacity is not confirmed."
    ],
    "data_quality": "partial"
  }
}
```

## 10. Revenue API

### 10.1 POST /api/revenue/calculate

Calculates preliminary BESS financial metrics.

Request:

```json
{
  "country_code": "DE",
  "power_mw": 50,
  "capacity_mwh": 100,
  "capex_eur_mwh": 350000,
  "grid_connection_cost_eur": 5000000,
  "opex_eur_mw_year": 25000,
  "round_trip_efficiency": 0.86,
  "annual_degradation": 0.025,
  "operating_years": 15,
  "debt_ratio": 0.70,
  "interest_rate": 0.055,
  "loan_tenor_years": 12,
  "merchant_revenue_eur_mw_year": 85000,
  "tolling_revenue_eur_mw_year": 0,
  "discount_rate": 0.08
}
```

Response:

```json
{
  "data": {
    "power_mw": 50,
    "capacity_mwh": 100,
    "total_capex_eur": 40000000,
    "annual_revenue_eur": 4250000,
    "annual_opex_eur": 1250000,
    "ebitda_eur": 3000000,
    "npv_eur": 5200000,
    "project_irr": 0.092,
    "equity_irr": 0.118,
    "payback_years": 9.5,
    "simplified_dscr": 1.35,
    "disclaimer": "Preliminary screening estimate only. Not investment advice."
  }
}
```

### 10.2 POST /api/revenue/compare-duration

Compares 2h and 4h BESS cases.

Request:

```json
{
  "country_code": "DE",
  "power_mw": 50,
  "durations_h": [2, 4],
  "capex_eur_mwh": 350000,
  "opex_eur_mw_year": 25000,
  "discount_rate": 0.08
}
```

Response:

```json
{
  "data": [
    {
      "duration_h": 2,
      "capacity_mwh": 100,
      "annual_revenue_eur": 4250000,
      "project_irr": 0.092
    },
    {
      "duration_h": 4,
      "capacity_mwh": 200,
      "annual_revenue_eur": 6500000,
      "project_irr": 0.081
    }
  ]
}
```

## 11. Pipeline API

### 11.1 GET /api/pipeline/projects

Protected.

Returns projects saved by the current user or organization.

Query parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| stage | string | no | Pipeline stage |
| country_code | string | no | Country filter |

Response:

```json
{
  "data": [
    {
      "project_id": "proj_001",
      "site_id": "site_001",
      "project_name": "DE BESS Candidate 001",
      "country_code": "DE",
      "power_mw": 50,
      "capacity_mwh": 100,
      "stage": "Screening",
      "total_score": 80.7,
      "estimated_irr": 0.092,
      "risk_level": "medium",
      "owner_user_id": "user_001",
      "next_action": "Contact DSO for grid pre-check",
      "due_date": "2026-07-01"
    }
  ]
}
```

### 11.2 POST /api/pipeline/projects

Protected.

Saves a site to pipeline or creates a new project.

Request:

```json
{
  "site_id": "site_001",
  "project_name": "DE BESS Candidate 001",
  "power_mw": 50,
  "capacity_mwh": 100,
  "stage": "Screening",
  "next_action": "Contact DSO for grid pre-check",
  "due_date": "2026-07-01"
}
```

Response:

```json
{
  "data": {
    "project_id": "proj_001",
    "status": "created"
  }
}
```

### 11.3 GET /api/pipeline/projects/{project_id}

Protected.

Returns project detail.

Response:

```json
{
  "data": {
    "project_id": "proj_001",
    "site_id": "site_001",
    "project_name": "DE BESS Candidate 001",
    "country_code": "DE",
    "power_mw": 50,
    "capacity_mwh": 100,
    "stage": "Screening",
    "notes": "Early-stage opportunity.",
    "created_at": "2026-06-15T00:00:00Z",
    "updated_at": "2026-06-15T00:00:00Z"
  }
}
```

### 11.4 PATCH /api/pipeline/projects/{project_id}

Protected.

Updates project metadata or stage.

Request:

```json
{
  "stage": "Grid Pre-check",
  "next_action": "Prepare DSO data sheet",
  "due_date": "2026-07-15",
  "notes": "Moved after internal screening."
}
```

Response:

```json
{
  "data": {
    "project_id": "proj_001",
    "status": "updated"
  }
}
```

### 11.5 DELETE /api/pipeline/projects/{project_id}

Protected.

Deletes or archives a project.

Response:

```json
{
  "data": {
    "project_id": "proj_001",
    "status": "deleted"
  }
}
```

## 12. Reports API

### 12.1 POST /api/reports/site-screening

Protected.

Generates a one-page site screening report.

Request:

```json
{
  "site_id": "site_001",
  "format": "pdf",
  "include_financials": true,
  "include_disclaimer": true
}
```

Response:

```json
{
  "data": {
    "report_id": "report_001",
    "status": "generated",
    "download_url": "/api/reports/report_001/download",
    "format": "pdf"
  }
}
```

### 12.2 GET /api/reports/{report_id}/download

Protected.

Downloads report file.

Response:

- Binary file response for PDF.
- Markdown text if format is markdown.

## 13. Admin API

### 13.1 GET /api/admin/data-status

Admin only.

Returns data status summary.

Response:

```json
{
  "data": {
    "last_price_import_at": "2026-06-15T00:00:00Z",
    "last_scoring_run_at": "2026-06-15T01:00:00Z",
    "price_record_count": 35040,
    "candidate_site_count": 100,
    "grid_asset_count": 1000,
    "latest_job_status": "success",
    "errors": []
  }
}
```

### 13.2 POST /api/admin/data-refresh

Admin only.

Starts data refresh job.

Request:

```json
{
  "job_type": "price_import",
  "country_code": "DE",
  "from_date": "2025-01-01",
  "to_date": "2025-12-31"
}
```

Response:

```json
{
  "data": {
    "job_id": "job_001",
    "status": "queued"
  }
}
```

## 14. Data Models

### 14.1 Country

```json
{
  "country_code": "DE",
  "country_name": "Germany",
  "bidding_zone": "DE-LU",
  "currency": "EUR",
  "market_operator": "EPEX SPOT",
  "main_grid_operators": ["50Hertz", "TenneT", "Amprion", "TransnetBW"],
  "regulatory_summary": "string"
}
```

### 14.2 Price Record

```json
{
  "timestamp": "2025-01-01T00:00:00Z",
  "country_code": "DE",
  "bidding_zone": "DE-LU",
  "market_type": "day_ahead",
  "price_eur_mwh": 75.4,
  "source": "ENTSO-E"
}
```

### 14.3 Candidate Site

```json
{
  "site_id": "site_001",
  "site_name": "DE Candidate Site 001",
  "country_code": "DE",
  "geometry": {},
  "area_m2": 42000,
  "land_use": "industrial",
  "estimated_power_mw": 50,
  "estimated_capacity_mwh": 100,
  "nearest_substation_distance_km": 1.8,
  "possible_voltage_kv": 110,
  "total_score": 80.7
}
```

### 14.4 Score Object

```json
{
  "market_revenue_score": 88,
  "grid_connection_score": 76,
  "land_suitability_score": 82,
  "permitting_risk_score": 70,
  "community_sentiment_score": 65,
  "environmental_constraint_score": 90,
  "total_score": 80.7
}
```

## 15. Pipeline Stage Enum

Allowed values:

```text
Screening
Land Contact
Grid Pre-check
Permitting
Financial Model
IC Review
SPA / Acquisition
EPC Tender
Financing
Ready-to-build
COD
```

## 16. Risk Level Enum

Allowed values:

```text
low
medium
high
unknown
```

## 17. Score Class Enum

Allowed values:

```text
A
B
C
D
E
```

Indicative interpretation:

| Class | Score Range | Meaning |
|---|---:|---|
| A | 80-100 | Strong opportunity |
| B | 65-79 | Promising |
| C | 50-64 | Requires caution |
| D | 35-49 | Weak opportunity |
| E | 0-34 | Not recommended |

## 18. API Implementation Notes

1. Backend should expose OpenAPI documentation.
2. All monetary values should be stored as decimal-compatible values.
3. All timestamps should be UTC.
4. Geometry should use GeoJSON in API responses.
5. Database should use PostGIS geometry types.
6. Mock data must be clearly labeled.
7. Revenue and score calculations must be deterministic and unit tested.
8. API should not claim confirmed grid capacity unless such data is explicitly verified.
