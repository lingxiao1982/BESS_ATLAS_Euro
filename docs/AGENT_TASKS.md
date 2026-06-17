# BESSAtlas Europe Agent Tasks

## 1. Purpose

This document defines how VS Code, Claude Code, Codex, and Cursor should work together in parallel to develop BESSAtlas Europe.

The goal is to accelerate development while preventing different AI agents from overwriting each other's work.

## 2. Golden Rules

1. Do not allow multiple agents to modify the same directory at the same time.
2. Every agent must read `docs/PRD.md`, `docs/API_SPEC.md`, and `docs/ACCEPTANCE.md` before coding.
3. Every agent must create or update tests for its own module.
4. Every agent must run relevant tests before final delivery.
5. Every agent must produce a `Final Delivery Report` after completing its work.
6. No agent may push directly to `main`.
7. No agent may perform destructive database operations without explicit human approval.
8. No agent may expose API keys, secrets, or credentials in code.
9. Mock data must be labeled as mock data.
10. If implementation differs from the API spec, the agent must update `docs/API_SPEC_CHANGELOG.md` and explain why.

## 3. Repository Structure

```text
bessatlas-europe/
├── apps/
│   ├── web/                 # Cursor owns this directory
│   └── api/                 # Claude Code owns this directory
├── packages/
│   ├── shared-types/        # Shared ownership, changes require coordination
│   ├── scoring-engine/      # Codex owns this directory
│   ├── revenue-engine/      # Codex owns this directory
│   └── report-generator/    # Claude Code owns this directory
├── data-pipelines/
│   ├── entsoe/              # Codex owns this directory
│   ├── osm/                 # Codex owns this directory
│   ├── land/                # Codex owns this directory
│   └── sentiment/           # Codex owns this directory
├── database/                # Claude Code owns this directory
├── docs/                    # Claude Code owns baseline docs; others may propose changes
├── tests/                   # Shared test coordination
└── docker-compose.yml       # Claude Code owns baseline infrastructure
```

## 4. Branch Strategy

Use the following branches:

```text
main
staging
feature/backend-api
feature/frontend-webgis
feature/data-pipelines
feature/scoring-revenue
feature/report-generator
feature/docs-product
```

Rules:

1. `main` is always stable.
2. `staging` is the integration branch.
3. Each agent works on its own feature branch.
4. Human owner reviews and merges feature branches into `staging`.
5. Merge to `main` only after acceptance criteria are met.

## 5. Tool Roles

| Tool | Role | Primary Responsibility |
|---|---|---|
| VS Code | Human-controlled integration workspace | Git, merge review, local testing, deployment |
| Claude Code | Backend architect and documentation engineer | API, database, backend, reports, docs |
| Codex | Data and algorithm engineer | ENTSO-E pipeline, scoring, revenue engine, data fixtures |
| Cursor | Frontend and UI engineer | Next.js app, Web-GIS map, dashboard, pages |

## 6. Task 0: Human Setup in VS Code

### Owner

Human / VS Code

### Objective

Create the initial repository and development environment.

### Required Actions

1. Create GitHub repository `bessatlas-europe`.
2. Clone repository locally.
3. Create the directory structure.
4. Add the four baseline documents:
   - `docs/PRD.md`
   - `docs/ACCEPTANCE.md`
   - `docs/API_SPEC.md`
   - `docs/AGENT_TASKS.md`
5. Create `README.md`.
6. Create `.gitignore`.
7. Create `.env.example`.
8. Create branches for each agent.

### Suggested Commands

```bash
git checkout -b staging
git checkout -b feature/backend-api
git checkout -b feature/frontend-webgis
git checkout -b feature/data-pipelines
git checkout -b feature/scoring-revenue
git checkout -b feature/report-generator
git checkout -b feature/docs-product
```

### Acceptance Criteria

- Repository exists.
- Directory structure exists.
- Docs exist.
- Branches exist.
- No secrets are committed.

## 7. Claude Code Task 1: Backend Foundation

### Branch

`feature/backend-api`

### Allowed Directories

Claude Code may modify:

```text
apps/api/
database/
docs/
packages/report-generator/
docker-compose.yml
README.md
.env.example
```

Claude Code must not modify:

```text
apps/web/
data-pipelines/
packages/scoring-engine/
packages/revenue-engine/
```

### Prompt for Claude Code

```text
You are the backend architect and documentation engineer for BESSAtlas Europe.

Before coding, read:
- docs/PRD.md
- docs/API_SPEC.md
- docs/ACCEPTANCE.md
- docs/AGENT_TASKS.md

Project goal:
Build the backend for a Web-GIS and investment intelligence platform focused on standalone BESS projects in Germany, Netherlands, Belgium, and Austria.

Technology:
- FastAPI
- PostgreSQL + PostGIS
- SQLAlchemy or SQLModel
- Alembic migrations
- Pytest
- Pydantic models

Your tasks:
1. Create apps/api FastAPI project structure.
2. Implement /api/health.
3. Implement countries API.
4. Implement price analytics API using database or mock fixtures.
5. Implement candidate sites API.
6. Implement site evaluation endpoint integrated with placeholder scoring interface.
7. Implement revenue calculation endpoint integrated with placeholder revenue interface.
8. Implement project pipeline API.
9. Implement admin data status API.
10. Design database schema in database/migrations.
11. Prepare docker-compose for API + PostgreSQL + PostGIS.
12. Add pytest tests for all implemented endpoints.
13. Ensure all API responses follow docs/API_SPEC.md.
14. Do not modify apps/web.
15. Do not modify data-pipelines.
16. Do not commit secrets.
17. Run tests and fix failures.
18. Produce Final Delivery Report.

When uncertain, make reasonable engineering assumptions, document them, and continue.
```

### Deliverables

1. FastAPI backend.
2. Database models.
3. Migrations.
4. Seed data for MVP countries.
5. API tests.
6. OpenAPI docs.
7. Final Delivery Report.

### Acceptance Criteria

- `GET /api/health` works.
- Countries API works.
- Sites API works.
- Revenue API works with placeholder calculation.
- Pipeline API works.
- Tests pass.
- API follows API_SPEC.md.

## 8. Claude Code Task 2: Report Generator

### Branch

`feature/report-generator`

### Allowed Directories

```text
packages/report-generator/
apps/api/
docs/
```

### Prompt for Claude Code

```text
You are responsible for the BESSAtlas Europe report generator.

Before coding, read:
- docs/PRD.md
- docs/API_SPEC.md
- docs/ACCEPTANCE.md

Your tasks:
1. Implement one-page site screening report generator.
2. Generate report in Markdown first.
3. Add PDF export if feasible in current environment.
4. Integrate with POST /api/reports/site-screening.
5. Include required report sections:
   - Site summary
   - Market opportunity
   - Grid connection summary
   - Land and permitting summary
   - Environmental and community risks
   - Preliminary financial results
   - Red flags
   - Recommended next steps
   - Disclaimer
6. Add tests for Markdown report generation.
7. Do not modify apps/web.
8. Produce Final Delivery Report.
```

### Deliverables

1. Report generator package.
2. Report API integration.
3. Markdown report template.
4. PDF export if feasible.
5. Tests.
6. Final Delivery Report.

## 9. Codex Task 1: Data Pipelines

### Branch

`feature/data-pipelines`

### Allowed Directories

Codex may modify:

```text
data-pipelines/
packages/shared-types/
tests/
docs/API_SPEC_CHANGELOG.md
```

Codex must not modify:

```text
apps/web/
apps/api/
database/
```

### Prompt for Codex

```text
You are the data pipeline engineer for BESSAtlas Europe.

Before coding, read:
- docs/PRD.md
- docs/API_SPEC.md
- docs/ACCEPTANCE.md
- docs/AGENT_TASKS.md

Project goal:
Create data pipelines for electricity prices, grid assets, land data, environmental data, and mock candidate BESS sites for Germany, Netherlands, Belgium, and Austria.

Your tasks:
1. Create data-pipelines project structure.
2. Implement ENTSO-E day-ahead price data pipeline interface.
3. Support fixture CSV import for offline testing.
4. Calculate price analytics:
   - average price
   - max price
   - min price
   - daily spread
   - monthly spread
   - negative price hours
   - high price hours
   - volatility index
   - missing hours
5. Create mock candidate site generator for MVP countries.
6. Create mock grid asset generator for substations and lines.
7. Export data as CSV and Parquet where possible.
8. Add tests for analytics functions.
9. Label all mock data clearly.
10. Do not modify apps/api or apps/web.
11. Run tests and fix failures.
12. Produce Final Delivery Report.

If real ENTSO-E API credentials are unavailable, implement the pipeline interface and use local fixture data for tests.
```

### Deliverables

1. ENTSO-E pipeline interface.
2. Fixture importer.
3. Price analytics module.
4. Mock site generator.
5. Mock grid asset generator.
6. CSV/Parquet output examples.
7. Tests.
8. Final Delivery Report.

### Acceptance Criteria

- Fixture price data can be imported.
- Daily spread calculation works.
- Negative price hours calculation works.
- Volatility index is documented and deterministic.
- Mock candidate sites are generated for DE, NL, BE, and AT.
- Tests pass.

## 10. Codex Task 2: Scoring and Revenue Engines

### Branch

`feature/scoring-revenue`

### Allowed Directories

```text
packages/scoring-engine/
packages/revenue-engine/
packages/shared-types/
tests/
docs/API_SPEC_CHANGELOG.md
```

Codex must not modify:

```text
apps/web/
apps/api/
database/
```

### Prompt for Codex

```text
You are the scoring and revenue algorithm engineer for BESSAtlas Europe.

Before coding, read:
- docs/PRD.md
- docs/API_SPEC.md
- docs/ACCEPTANCE.md

Your tasks:
1. Implement BESS Suitability Score.
2. Implement six component scores:
   - Market Revenue Score
   - Grid Connection Score
   - Land Suitability Score
   - Permitting Risk Score
   - Community Sentiment Score
   - Environmental Constraint Score
3. Use the exact weights from the PRD and API spec:
   - Market Revenue Score: 25%
   - Grid Connection Score: 25%
   - Land Suitability Score: 15%
   - Permitting Risk Score: 15%
   - Community Sentiment Score: 10%
   - Environmental Constraint Score: 10%
4. Ensure every component score is between 0 and 100.
5. Generate human-readable score explanations.
6. Implement missing data behavior.
7. Implement preliminary BESS revenue model.
8. Implement 2h/4h duration comparison.
9. Calculate annual revenue, EBITDA, NPV, project IRR, equity IRR, payback period, simplified DSCR.
10. Add unit tests.
11. Do not modify apps/api or apps/web.
12. Run tests and fix failures.
13. Produce Final Delivery Report.

The models are preliminary screening models. Do not claim investment-grade accuracy.
```

### Deliverables

1. Scoring engine.
2. Revenue engine.
3. Type definitions.
4. Unit tests.
5. Documentation for formulas.
6. Final Delivery Report.

### Acceptance Criteria

- Total score uses exact weights.
- All component scores are within 0-100.
- Missing data behavior is deterministic.
- Revenue model returns required outputs.
- 2h/4h comparison works.
- Tests pass.

## 11. Cursor Task 1: Frontend Web-GIS Application

### Branch

`feature/frontend-webgis`

### Allowed Directories

Cursor may modify:

```text
apps/web/
packages/shared-types/
```

Cursor must not modify:

```text
apps/api/
data-pipelines/
database/
packages/scoring-engine/
packages/revenue-engine/
packages/report-generator/
```

### Prompt for Cursor

```text
You are the frontend engineer for BESSAtlas Europe.

Before coding, read:
- docs/PRD.md
- docs/API_SPEC.md
- docs/ACCEPTANCE.md
- docs/AGENT_TASKS.md

Project goal:
Build the frontend for a Web-GIS and investment intelligence platform focused on standalone BESS projects in Germany, Netherlands, Belgium, and Austria.

Technology:
- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui
- Mapbox GL or MapLibre GL
- Mock JSON data first

Your tasks:
1. Create apps/web Next.js application.
2. Build landing page.
3. Build login and basic auth UI placeholder.
4. Build dashboard.
5. Build European opportunity map page.
6. Build country detail page.
7. Build candidate site map page.
8. Build site detail page.
9. Build revenue calculator page.
10. Build project pipeline page.
11. Build report export page.
12. Use mock JSON data that matches docs/API_SPEC.md.
13. Add data status badges: real, estimated, mock, user_uploaded.
14. Add disclaimer text on revenue and score pages.
15. Add loading and error states.
16. Add basic frontend tests.
17. Do not modify apps/api, data-pipelines, database, or algorithm packages.
18. Run lint/build/tests and fix failures.
19. Produce Final Delivery Report.

If backend is not ready, continue using mock data and document integration points.
```

### Deliverables

1. Next.js app.
2. Responsive UI.
3. Web-GIS map page.
4. Dashboard.
5. Country pages.
6. Site pages.
7. Revenue calculator.
8. Pipeline board.
9. Report export UI.
10. Mock data.
11. Tests.
12. Final Delivery Report.

### Acceptance Criteria

- Frontend runs locally.
- Map page loads.
- Four MVP countries are visible.
- Candidate sites are visible.
- Site detail page renders all required fields.
- Revenue calculator validates inputs.
- Pipeline page supports stage movement at UI level.
- UI follows API_SPEC.md data shape.
- Build succeeds.

## 12. Shared Types Coordination

### Owner

Shared between Claude Code, Codex, and Cursor.

### Rules

1. Any change to `packages/shared-types/` must be documented.
2. Types must match `docs/API_SPEC.md`.
3. If a type changes, update frontend mock data and backend schemas.
4. Avoid breaking changes after frontend and backend start integration.

Recommended initial shared types:

```text
Country
MarketSummary
PriceRecord
PriceAnalytics
CandidateSite
SiteDetail
ScoreObject
RevenueInput
RevenueOutput
PipelineProject
ReportRequest
ReportResponse
```

## 13. Integration Plan

### Step 1: Mock Frontend and Backend Separately

- Cursor builds frontend using mock JSON.
- Claude Code builds backend using seed/mock database data.
- Codex builds algorithms with fixture data.

### Step 2: Contract Check

- Compare frontend mock JSON with API responses.
- Fix mismatches in `staging` branch.

### Step 3: Backend Connects to Algorithms

- Backend calls scoring and revenue packages.
- Replace placeholder logic.

### Step 4: Frontend Connects to Backend

- Replace mock data fetchers with API clients.
- Keep mock fallback mode for demo.

### Step 5: Full Acceptance Test

- Run backend tests.
- Run algorithm tests.
- Run frontend tests.
- Run manual acceptance checklist.

## 14. Testing Commands

Exact commands depend on the final stack, but each agent must provide working commands in its Final Delivery Report.

Suggested commands:

### Backend

```bash
cd apps/api
pytest
uvicorn app.main:app --reload
```

### Frontend

```bash
cd apps/web
npm install
npm run lint
npm run test
npm run build
npm run dev
```

### Data and Algorithms

```bash
pytest tests
python -m data_pipelines.entsoe.import_fixture
python -m packages.scoring_engine.tests
python -m packages.revenue_engine.tests
```

## 15. Final Delivery Report Template

Every agent must produce a report using the following template:

```markdown
# Final Delivery Report

## Agent

Claude Code / Codex / Cursor

## Branch

feature/xxx

## Scope Completed

- Item 1
- Item 2
- Item 3

## Files Created or Modified

- path/to/file
- path/to/file

## Tests Run

| Command | Result |
|---|---|
| command | pass/fail |

## Known Limitations

- Limitation 1
- Limitation 2

## Assumptions Made

- Assumption 1
- Assumption 2

## API or Contract Changes

- None, or list changes

## Security Notes

- No secrets committed.
- Environment variables documented.

## Next Recommended Steps

- Step 1
- Step 2
```

## 16. Human Review Checklist

Before merging any agent branch into `staging`, the human reviewer should check:

- [ ] Agent only modified allowed directories.
- [ ] Tests were added or updated.
- [ ] Tests pass or failures are clearly explained.
- [ ] API shapes match `docs/API_SPEC.md`.
- [ ] No secrets are committed.
- [ ] Mock data is labeled.
- [ ] README or setup instructions are updated.
- [ ] Final Delivery Report exists.

## 17. Merge Order

Recommended merge order:

1. `feature/docs-product`
2. `feature/scoring-revenue`
3. `feature/data-pipelines`
4. `feature/backend-api`
5. `feature/report-generator`
6. `feature/frontend-webgis`
7. Integration fixes into `staging`
8. Final acceptance into `main`

## 18. Stop Conditions

Agents must stop and ask for human approval before:

1. Deleting large directories.
2. Rewriting Git history.
3. Changing production deployment settings.
4. Running destructive database migrations.
5. Pushing to `main`.
6. Adding paid third-party services.
7. Adding or exposing API keys.
8. Changing core business assumptions, such as scoring weights or target countries.

## 19. Recommended First Development Sequence

1. Human creates repository and docs.
2. Cursor creates static frontend with mock data.
3. Codex creates scoring and revenue engines.
4. Claude Code creates backend API and database.
5. Codex creates data pipeline fixtures.
6. Claude Code integrates algorithm packages.
7. Cursor connects frontend to backend APIs.
8. Full acceptance test.
9. Deploy demo.

## 20. MVP Demo Script

The final MVP demo should show:

1. User logs in.
2. User opens dashboard.
3. User opens European map.
4. User compares Germany, Netherlands, Belgium, and Austria.
5. User opens Germany detail page.
6. User opens candidate site map.
7. User filters candidate sites.
8. User opens one site detail page.
9. User reviews BESS score and red flags.
10. User runs 2h/4h revenue comparison.
11. User saves site to pipeline.
12. User moves project from Screening to Grid Pre-check.
13. User exports one-page site screening report.
