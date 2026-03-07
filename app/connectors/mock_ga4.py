from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from app.connectors.base import IngestResult
from app.models import GA4Timeseries


class MockGA4Connector:
    def __init__(self, path: str = "data/mock_ga4.csv") -> None:
        self.path = Path(path)

    def ingest(self, db: Session, since_cursor: str | None = None) -> IngestResult:
        if not self.path.exists():
            return IngestResult(rows_ingested=0, next_cursor=since_cursor)
        rows = 0
        latest_cursor = since_cursor
        since_date = date.fromisoformat(since_cursor) if since_cursor else None
        with self.path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                row_date = date.fromisoformat(row["date"])
                if since_date and row_date <= since_date:
                    continue

                existing = (
                    db.query(GA4Timeseries)
                    .filter(
                        GA4Timeseries.date == row_date,
                        GA4Timeseries.scope_level == row["scope_level"],
                        GA4Timeseries.scope_id == row["scope_id"],
                    )
                    .first()
                )
                if existing:
                    existing.parent_scope_level = row.get("parent_scope_level") or None
                    existing.parent_scope_id = row.get("parent_scope_id") or None
                    existing.revenue = float(row["revenue"])
                    existing.spend = float(row["spend"])
                    existing.cpc = float(row["cpc"])
                    existing.ctr = float(row["ctr"])
                    existing.cpa = float(row["cpa"])
                    existing.conv_rate = float(row["conv_rate"])
                    existing.roas = float(row["roas"])
                else:
                    point = GA4Timeseries(
                        date=row_date,
                        scope_level=row["scope_level"],
                        scope_id=row["scope_id"],
                        parent_scope_level=row.get("parent_scope_level") or None,
                        parent_scope_id=row.get("parent_scope_id") or None,
                        revenue=float(row["revenue"]),
                        spend=float(row["spend"]),
                        cpc=float(row["cpc"]),
                        ctr=float(row["ctr"]),
                        cpa=float(row["cpa"]),
                        conv_rate=float(row["conv_rate"]),
                        roas=float(row["roas"]),
                    )
                    db.add(point)
                    rows += 1
                latest_cursor = max(latest_cursor or row_date.isoformat(), row_date.isoformat())
        return IngestResult(rows_ingested=rows, next_cursor=latest_cursor)
