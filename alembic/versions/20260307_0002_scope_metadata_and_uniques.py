"""scope metadata and unique constraints

Revision ID: 20260307_0002
Revises: 20260307_0001
Create Date: 2026-03-07 00:30:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260307_0002"
down_revision = "20260307_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    ce_cols = {c["name"] for c in inspector.get_columns("change_events")}
    if "parent_scope_level" not in ce_cols:
        op.add_column("change_events", sa.Column("parent_scope_level", sa.String(length=50), nullable=True))
    if "parent_scope_id" not in ce_cols:
        op.add_column("change_events", sa.Column("parent_scope_id", sa.String(length=128), nullable=True))
    if "entity_name" not in ce_cols:
        op.add_column("change_events", sa.Column("entity_name", sa.String(length=255), nullable=True))

    ga_cols = {c["name"] for c in inspector.get_columns("ga4_timeseries")}
    if "parent_scope_level" not in ga_cols:
        op.add_column("ga4_timeseries", sa.Column("parent_scope_level", sa.String(length=50), nullable=True))
    if "parent_scope_id" not in ga_cols:
        op.add_column("ga4_timeseries", sa.Column("parent_scope_id", sa.String(length=128), nullable=True))

    ce_indexes = {i["name"] for i in inspector.get_indexes("change_events")}
    if "uq_change_event_key" not in ce_indexes:
        op.create_index(
            "uq_change_event_key",
            "change_events",
            ["timestamp", "scope_level", "scope_id", "change_type"],
            unique=True,
        )

    ga_indexes = {i["name"] for i in inspector.get_indexes("ga4_timeseries")}
    if "uq_ga4_timeseries_key" not in ga_indexes:
        op.create_index(
            "uq_ga4_timeseries_key",
            "ga4_timeseries",
            ["date", "scope_level", "scope_id"],
            unique=True,
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    ga_indexes = {i["name"] for i in inspector.get_indexes("ga4_timeseries")}
    ce_indexes = {i["name"] for i in inspector.get_indexes("change_events")}
    if "uq_ga4_timeseries_key" in ga_indexes:
        op.drop_index("uq_ga4_timeseries_key", table_name="ga4_timeseries")
    if "uq_change_event_key" in ce_indexes:
        op.drop_index("uq_change_event_key", table_name="change_events")
