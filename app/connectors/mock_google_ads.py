from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.connectors.base import IngestResult
from app.models import ChangeEvent


class MockGoogleAdsConnector:
    def __init__(self, path: str = "data/mock_changes.csv") -> None:
        self.path = Path(path)

    def ingest(self, db: Session, batch_id: str, since_cursor: str | None = None) -> IngestResult:
        if not self.path.exists():
            return IngestResult(rows_ingested=0, next_cursor=since_cursor)
        rows = 0
        latest_cursor = since_cursor
        since_dt = datetime.fromisoformat(since_cursor) if since_cursor else None
        with self.path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                event_ts = datetime.fromisoformat(row["timestamp"])
                if since_dt and event_ts <= since_dt:
                    continue
                exists = (
                    db.query(ChangeEvent)
                    .filter(
                        ChangeEvent.timestamp == event_ts,
                        ChangeEvent.scope_level == row["scope_level"],
                        ChangeEvent.scope_id == row["scope_id"],
                        ChangeEvent.change_type == row["change_type"],
                    )
                    .first()
                )
                if exists:
                    latest_cursor = max(latest_cursor or event_ts.isoformat(), event_ts.isoformat())
                    continue
                event = ChangeEvent(
                    timestamp=event_ts,
                    scope_level=row["scope_level"],
                    scope_id=row["scope_id"],
                    parent_scope_level=row.get("parent_scope_level") or None,
                    parent_scope_id=row.get("parent_scope_id") or None,
                    entity_name=row.get("entity_name") or row["scope_id"],
                    change_type=row["change_type"],
                    change_payload={"details": row.get("change_payload", "")},
                    batch_id=batch_id,
                )
                db.add(event)
                rows += 1
                latest_cursor = max(latest_cursor or event_ts.isoformat(), event_ts.isoformat())
        return IngestResult(rows_ingested=rows, next_cursor=latest_cursor)
