# GA4 Annotation Engine v1 (Portfolio)

Local-first app that ingests Google Ads change events + GA4 performance, groups overlapping changes, and emits statistically significant annotations with recommended actions.

## Finalized v1 defaults
- ROAS significance method: bootstrap difference-of-means (two-sided p-value).
- Minimum detectable effect: `abs(ROAS delta) >= 10%` and `p < 0.05`.
- Grouping window: `48 hours`.
- Refresh cadence: twice daily at 06:00 and 18:00 America/Los_Angeles.

## Current build status
- Sprint 1 complete: schema, demo pipeline, dashboard shell, annotation engine.
- Sprint 2 in progress: connector abstraction, incremental checkpoints, retry wrapper, sync observability APIs.
- Live connectors now implemented with env-based auth/config (`source=live`).
- Infra upgrade complete: FastAPI lifespan handlers + Alembic migration scaffolding.

## Stack
- FastAPI
- SQLite (SQLAlchemy)
- APScheduler
- Alembic
- Dashboard: Jinja + Chart.js

## API contracts
- `GET /api/health`
- `POST /api/sync/run?source=mock|live`
- `GET /api/timeseries`
- `GET /api/annotations`
- `GET /api/sync-runs`
- `GET /api/sync-checkpoints`
- `GET /api/scopes/summary?scope_level=account|campaign|ad_group|keyword`
- `GET /api/changes/recent?scope_level=...&scope_id=...`

## Run locally (demo mode)
```bash
cd /Users/dadmin/Documents/Playground/ga4-annotation-engine
python3 -m venv .venv
source .venv/bin/activate
pip install .[dev]
uvicorn app.main:app --reload --port 8001
```
Open `http://127.0.0.1:8001`.

Dashboard now includes:
- KPI cards + timeline with annotation markers
- Impact snapshot chart
- Sync health/checkpoint panel
- Drill-down explorer for account/campaign/ad group/keyword scope summaries and recent changes

Hardening now includes:
- Connector error classification (`config`, `retryable`, `fatal`)
- Retry wrapper only retries transient connector failures
- DB-level uniqueness keys for `change_events` and `ga4_timeseries`
- Annotation guardrails (minimum volume + weekday alignment + baseline stability)

## Live connector setup
Install live deps:
```bash
pip install .[live]
```

Set env vars:
```bash
export GA4_PROPERTY_ID="123456789"
export GOOGLE_APPLICATION_CREDENTIALS="/abs/path/service-account.json"

export GOOGLE_ADS_CUSTOMER_ID="1234567890"
export GOOGLE_ADS_DEVELOPER_TOKEN="..."
export GOOGLE_ADS_CLIENT_ID="..."
export GOOGLE_ADS_CLIENT_SECRET="..."
export GOOGLE_ADS_REFRESH_TOKEN="..."
# optional for manager-account context
export GOOGLE_ADS_LOGIN_CUSTOMER_ID="..."

# optional annotation-quality guardrails
export ANNOTATION_MIN_CLICKS="150"
export ANNOTATION_MIN_CONVERSIONS="10"
export ANNOTATION_MAX_BASELINE_CV="0.5"
```

Then run sync with live data:
- Dashboard: choose `Live APIs` in the source dropdown and click sync.
- API: `POST /api/sync/run?source=live`

## Migrations (Alembic)
Initial migration is included.

Run migrations:
```bash
alembic upgrade head
```

If your DB already exists from pre-Alembic runs (tables already created), initialize migration state once with:
```bash
alembic stamp head
```

Create a new migration after model changes:
```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

## Data model tables
- `change_events(timestamp, scope_level, scope_id, parent_scope_level, parent_scope_id, entity_name, change_type, change_payload, batch_id)`
- `ga4_timeseries(date, scope_level, scope_id, parent_scope_level, parent_scope_id, revenue, spend, cpc, ctr, cpa, conv_rate, roas)`
- `annotation_batches(batch_id, start_date, end_date, grouped_changes, confidence, summary, recommendations)`
- `annotation_impacts(batch_id, metric_name, baseline_value, post_value, delta_pct, p_value, significant)`
- `sync_runs(source, started_at, completed_at, status, rows_ingested, errors)`
- `sync_checkpoints(source, cursor, updated_at)`

## Roadmap
- MCC multi-account support
- Adobe Analytics connector
- Meta Ads connector
