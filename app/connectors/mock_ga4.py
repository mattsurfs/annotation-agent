from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import GA4Timeseries


class MockGA4Connector:
    def __init__(self, path: str = "data/mock_ga4.csv") -> None:
        self.path = Path(path)

    def ingest(self, db: Session) -> int:
        if not self.path.exists():
            return 0
        rows = 0
        with self.path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                point = GA4Timeseries(
                    date=date.fromisoformat(row["date"]),
                    scope_level=row["scope_level"],
                    scope_id=row["scope_id"],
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
        return rows
