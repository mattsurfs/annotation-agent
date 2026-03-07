from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from sqlalchemy.orm import Session


@dataclass
class IngestResult:
    rows_ingested: int
    next_cursor: str | None


class ChangeConnector(Protocol):
    def ingest(self, db: Session, batch_id: str, since_cursor: str | None = None) -> IngestResult:
        ...


class MetricsConnector(Protocol):
    def ingest(self, db: Session, since_cursor: str | None = None) -> IngestResult:
        ...
