from sqlalchemy import JSON, Boolean, Column, Date, DateTime, Float, Integer, String, Text, UniqueConstraint

from app.core.database import Base


class ChangeEvent(Base):
    __tablename__ = "change_events"
    __table_args__ = (
        UniqueConstraint("timestamp", "scope_level", "scope_id", "change_type", name="uq_change_event_key"),
    )

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    scope_level = Column(String(50), index=True, nullable=False)
    scope_id = Column(String(128), index=True, nullable=False)
    parent_scope_level = Column(String(50), nullable=True)
    parent_scope_id = Column(String(128), nullable=True)
    entity_name = Column(String(255), nullable=True)
    change_type = Column(String(100), index=True, nullable=False)
    change_payload = Column(JSON, nullable=False)
    batch_id = Column(String(64), index=True, nullable=False)


class GA4Timeseries(Base):
    __tablename__ = "ga4_timeseries"
    __table_args__ = (
        UniqueConstraint("date", "scope_level", "scope_id", name="uq_ga4_timeseries_key"),
    )

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, index=True, nullable=False)
    scope_level = Column(String(50), index=True, nullable=False)
    scope_id = Column(String(128), index=True, nullable=False)
    parent_scope_level = Column(String(50), nullable=True)
    parent_scope_id = Column(String(128), nullable=True)
    revenue = Column(Float, nullable=False)
    spend = Column(Float, nullable=False)
    cpc = Column(Float, nullable=False)
    ctr = Column(Float, nullable=False)
    cpa = Column(Float, nullable=False)
    conv_rate = Column(Float, nullable=False)
    roas = Column(Float, nullable=False)


class AnnotationBatch(Base):
    __tablename__ = "annotation_batches"

    batch_id = Column(String(64), primary_key=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    grouped_changes = Column(JSON, nullable=False)
    confidence = Column(Float, nullable=False)
    summary = Column(Text, nullable=False)
    recommendations = Column(JSON, nullable=False)


class AnnotationImpact(Base):
    __tablename__ = "annotation_impacts"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(String(64), index=True, nullable=False)
    metric_name = Column(String(50), nullable=False)
    baseline_value = Column(Float, nullable=False)
    post_value = Column(Float, nullable=False)
    delta_pct = Column(Float, nullable=False)
    p_value = Column(Float, nullable=False)
    significant = Column(Boolean, nullable=False)


class SyncRun(Base):
    __tablename__ = "sync_runs"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(50), nullable=False)
    started_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    status = Column(String(30), nullable=False)
    rows_ingested = Column(Integer, nullable=False, default=0)
    errors = Column(Text, nullable=True)


class SyncCheckpoint(Base):
    __tablename__ = "sync_checkpoints"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(50), nullable=False, unique=True, index=True)
    cursor = Column(String(128), nullable=True)
    updated_at = Column(DateTime, nullable=False)
