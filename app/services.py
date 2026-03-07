from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.analysis.engine import generate_annotations
from app.connectors.factory import ConnectorFactory
from app.core.settings import settings
from app.core.retry import with_retry
from app.models import SyncCheckpoint, SyncRun


def _get_checkpoint(db: Session, source: str) -> str | None:
    row = db.query(SyncCheckpoint).filter(SyncCheckpoint.source == source).first()
    return row.cursor if row else None


def _set_checkpoint(db: Session, source: str, cursor: str | None) -> None:
    row = db.query(SyncCheckpoint).filter(SyncCheckpoint.source == source).first()
    if row:
        row.cursor = cursor
        row.updated_at = datetime.utcnow()
        return
    db.add(SyncCheckpoint(source=source, cursor=cursor, updated_at=datetime.utcnow()))


def run_sync_and_analysis(db: Session, source: str = "mock") -> dict:
    started = datetime.utcnow()
    run = SyncRun(source=source, started_at=started, status="running", rows_ingested=0, errors=None)
    db.add(run)
    db.flush()

    try:
        batch_id = started.strftime("sync-%Y%m%d%H%M%S")
        ads_connector, ga4_connector = ConnectorFactory.make(source)
        ads_cursor = _get_checkpoint(db, f"{source}:changes")
        ga4_cursor = _get_checkpoint(db, f"{source}:ga4")

        ads_result = with_retry(
            lambda: ads_connector.ingest(db, batch_id=batch_id, since_cursor=ads_cursor),
            retries=settings.ingest_retries,
            backoff_seconds=settings.ingest_retry_backoff_seconds,
        )
        ga4_result = with_retry(
            lambda: ga4_connector.ingest(db, since_cursor=ga4_cursor),
            retries=settings.ingest_retries,
            backoff_seconds=settings.ingest_retry_backoff_seconds,
        )
        rows = ads_result.rows_ingested + ga4_result.rows_ingested

        _set_checkpoint(db, f"{source}:changes", ads_result.next_cursor)
        _set_checkpoint(db, f"{source}:ga4", ga4_result.next_cursor)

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
