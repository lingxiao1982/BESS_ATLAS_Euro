# BESSAtlas Europe Final Delivery Report

## Scope

This delivery covers only data and algorithm work:

- `data-pipeline`
- `packages/scoring-engine`
- `packages/revenue-engine`

Frontend and backend business code under `apps/web` and `apps/api` was not edited.

## Delivered

- ENTSO-E day-ahead price client for DE, NL, BE, and AT, with XML parsing and deterministic synthetic fallback when `ENTSOE_API_TOKEN` is not configured.
- Mock day-ahead price dataset for the four MVP countries.
- Price analytics: daily spread, monthly spread, negative price hours, high price hours, missing hours, data quality flag, and volatility index.
- Volatility formula documented in code:

```text
volatility_index = sample_std(price_eur_mwh) / abs(mean_price_eur_mwh) * 100
```

- Market Revenue Score.
- BESS Suitability Score with acceptance weights:

```text
total_score =
0.25 * market_revenue_score
+ 0.25 * grid_connection_score
+ 0.15 * land_suitability_score
+ 0.15 * permitting_risk_score
+ 0.10 * community_sentiment_score
+ 0.10 * environmental_constraint_score
```

- 2h / 4h BESS simplified revenue model with annual revenue, EBITDA-style margin, NPV, IRR, payback, DSCR-style output in the TypeScript engine, and CSV/Parquet model output in the Python pipeline.
- Mock CSV and real Parquet outputs for frontend/backend ingestion.
- Unit tests for data pipeline, scoring engine, and revenue engine.

## Key Files

- `data-pipeline/src/bessatlas/entsoe_client.py`
- `data-pipeline/src/bessatlas/price_metrics.py`
- `data-pipeline/src/bessatlas/scoring/market.py`
- `data-pipeline/src/bessatlas/scoring/suitability.py`
- `data-pipeline/src/bessatlas/revenue_model.py`
- `data-pipeline/src/bessatlas/generate.py`
- `packages/scoring-engine/src/index.ts`
- `packages/revenue-engine/src/index.ts`

## Generated Outputs

Generated at `data-pipeline/output/`:

- `tabular/prices_dayahead.csv`
- `tabular/prices_dayahead.parquet`
- `tabular/price_daily_metrics.csv`
- `tabular/price_daily_metrics.parquet`
- `tabular/price_monthly_metrics.csv`
- `tabular/price_monthly_metrics.parquet`
- `tabular/zone_metrics_summary.csv`
- `tabular/zone_metrics_summary.parquet`
- `tabular/parcels.csv`
- `tabular/parcels.parquet`
- `tabular/projects.csv`
- `tabular/projects.parquet`
- `tabular/bess_revenue_model.csv`
- `tabular/bess_revenue_model.parquet`
- `api/countries.json`
- `api/parcels.json`
- `api/projects.json`
- `manifest.json`

Latest generation summary:

- Period: `2025-06-17T00:00:00+00:00` to `2026-06-17T00:00:00+00:00`
- Price rows: four countries, hourly synthetic/mock fallback
- Candidate sites: 48
- Projects: 20
- Parquet writer: real `pyarrow`

## Verification

Commands run successfully:

```bash
python -m pytest data-pipeline/tests
npm run test:scoring
npm run test:revenue
```

Results:

- `data-pipeline`: 34 passed
- `packages/scoring-engine`: 3 passed
- `packages/revenue-engine`: 4 passed

## Notes

- Live ENTSO-E import requires `ENTSOE_API_TOKEN`; without it, the pipeline clearly labels price data as `source=synthetic`, `data_source_type=mock`.
- Price analytics include `missing_hours` and `data_quality`, satisfying the mock/real data separation and incomplete-series handling requirements.
- The existing `packages/data-pipeline` TypeScript prototype remains present, but the official generated CSV/Parquet source for this delivery is `data-pipeline`.
