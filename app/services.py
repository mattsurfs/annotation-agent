from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.analysis.engine import generate_annotations
from app.connectors.mock_ga4 import MockGA4Connector
from app.connectors.mock_google_ads import MockGoogleAdsConnector
from app.models import SyncRun


def run_sync_and_analysis(db: Session, source: str = "mock") -> dict:
    started = datetime.utcnow()
    run = SyncRun(source=source, started_at=started, status="running", rows_ingested=0, errors=None)
    db.add(run)
    db.flush()

    try:
        batch_id = started.strftime("sync-%Y%m%d%H%M%S")
        rows = 0
        if source == "mock":
            rows += MockGoogleAdsConnector().ingest(db, batch_id=batch_id)
            rows += MockGA4Connector().ingest(db)
        else:
            raise ValueError(f"Unsupported source: {source}")

        annotations = generate_annotations(db, ingest_batch_id=batch_id)

        run.completed_at = datetime.utcnow()
        run.status = "success"
        run.rows_ingested = rows
        db.commit()
        return {"sync_run_id": run.id, "rows_ingested": rows, "annotations_created": annotations, "batch_id": batch_id}
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        run.completed_at = datetime.utcnow()
        run.status = "failed"
        run.errors = str(exc)
        db.add(run)
        db.commit()
        raise
