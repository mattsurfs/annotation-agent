# GA4 Annotation Engine v1 (Portfolio)

Local-first app that ingests Google Ads change events + GA4 performance, groups overlapping changes, and emits statistically significant annotations with recommended actions.

## Finalized v1 defaults
- ROAS significance method: bootstrap difference-of-means (two-sided p-value).
- Minimum detectable effect: `abs(ROAS delta) >= 10%` and `p < 0.05`.
- Grouping window: `48 hours`.
- Refresh cadence: twice daily at 06:00 and 18:00 America/Los_Angeles.

## Stack
- FastAPI
- SQLite (SQLAlchemy)
- APScheduler
- Lightweight dashboard (Jinja + Chart.js)

## Project layout
- `app/main.py` app entrypoint + dashboard route
- `app/api/routes.py` API contracts
- `app/models.py` data model
- `app/connectors/` ingestion connectors (mock CSV in v1 foundation)
- `app/analysis/` grouping, stats, annotation generation, recommendations
- `app/services.py` sync + analysis orchestration
- `data/` demo datasets and SQLite DB file
- `tests/` ingestion/statistics/API tests

## API contracts (v1)
- `GET /api/health`
- `POST /api/sync/run?source=mock`
- `GET /api/timeseries`
- `GET /api/annotations`
- `GET /api/sync-runs`

## Run locally
```bash
cd /Users/dadmin/Documents/Playground/ga4-annotation-engine
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000`.

## Demo flow
1. Click `Run Sync + Analysis`.
2. The app ingests `data/mock_changes.csv` + `data/mock_ga4.csv`.
3. Annotation batches appear when significance + effect thresholds are met.

## Data model tables
- `change_events(timestamp, scope_level, scope_id, change_type, change_payload, batch_id)`
- `ga4_timeseries(date, scope_level, scope_id, revenue, spend, cpc, ctr, cpa, conv_rate, roas)`
- `annotation_batches(batch_id, start_date, end_date, grouped_changes, confidence, summary, recommendations)`
- `annotation_impacts(batch_id, metric_name, baseline_value, post_value, delta_pct, p_value, significant)`
- `sync_runs(source, started_at, completed_at, status, rows_ingested, errors)`

## First 10 implementation tickets
1. Add OAuth/service-account auth plumbing for real Google Ads + GA4 APIs.
2. Replace mock connectors with incremental API sync connectors.
3. Add idempotency keys and upsert logic for ingestion safety.
4. Add retry policy with exponential backoff + error classification.
5. Add scope drill-down APIs (account -> campaign -> ad group -> keyword).
6. Add configurable windowing and alpha/effect thresholds per environment.
7. Add richer recommendation rules by change type combinations.
8. Add baseline quality guardrails (seasonality/weekpart checks).
9. Add MCC-ready account abstraction in schema/services.
10. Add export endpoints (JSON/CSV) for agent-to-agent consumption.

## Roadmap
- MCC multi-account support
- Adobe Analytics connector
- Meta Ads connector
