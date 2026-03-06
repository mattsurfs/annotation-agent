from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import ChangeEvent


class MockGoogleAdsConnector:
    def __init__(self, path: str = "data/mock_changes.csv") -> None:
        self.path = Path(path)

    def ingest(self, db: Session, batch_id: str) -> int:
        if not self.path.exists():
            return 0
        rows = 0
        with self.path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                event = ChangeEvent(
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    scope_level=row["scope_level"],
                    scope_id=row["scope_id"],
                    change_type=row["change_type"],
                    change_payload={"details": row.get("change_payload", "")},
                    batch_id=batch_id,
                )
                db.add(event)
                rows += 1
        return rows
