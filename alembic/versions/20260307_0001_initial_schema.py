"""initial schema

Revision ID: 20260307_0001
Revises:
Create Date: 2026-03-07 00:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260307_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "annotation_batches",
        sa.Column("batch_id", sa.String(length=64), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("grouped_changes", sa.JSON(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("recommendations", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("batch_id"),
    )

    op.create_table(
        "change_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(), nullable=False),
        sa.Column("scope_level", sa.String(length=50), nullable=False),
        sa.Column("scope_id", sa.String(length=128), nullable=False),
        sa.Column("change_type", sa.String(length=100), nullable=False),
        sa.Column("change_payload", sa.JSON(), nullable=False),
        sa.Column("batch_id", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_change_events_id", "change_events", ["id"], unique=False)
    op.create_index("ix_change_events_timestamp", "change_events", ["timestamp"], unique=False)
    op.create_index("ix_change_events_scope_level", "change_events", ["scope_level"], unique=False)
    op.create_index("ix_change_events_scope_id", "change_events", ["scope_id"], unique=False)
    op.create_index("ix_change_events_change_type", "change_events", ["change_type"], unique=False)
    op.create_index("ix_change_events_batch_id", "change_events", ["batch_id"], unique=False)

    op.create_table(
        "ga4_timeseries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("scope_level", sa.String(length=50), nullable=False),
        sa.Column("scope_id", sa.String(length=128), nullable=False),
        sa.Column("revenue", sa.Float(), nullable=False),
        sa.Column("spend", sa.Float(), nullable=False),
        sa.Column("cpc", sa.Float(), nullable=False),
        sa.Column("ctr", sa.Float(), nullable=False),
        sa.Column("cpa", sa.Float(), nullable=False),
        sa.Column("conv_rate", sa.Float(), nullable=False),
        sa.Column("roas", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ga4_timeseries_id", "ga4_timeseries", ["id"], unique=False)
    op.create_index("ix_ga4_timeseries_date", "ga4_timeseries", ["date"], unique=False)
    op.create_index("ix_ga4_timeseries_scope_level", "ga4_timeseries", ["scope_level"], unique=False)
    op.create_index("ix_ga4_timeseries_scope_id", "ga4_timeseries", ["scope_id"], unique=False)

    op.create_table(
        "annotation_impacts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.String(length=64), nullable=False),
        sa.Column("metric_name", sa.String(length=50), nullable=False),
        sa.Column("baseline_value", sa.Float(), nullable=False),
        sa.Column("post_value", sa.Float(), nullable=False),
        sa.Column("delta_pct", sa.Float(), nullable=False),
        sa.Column("p_value", sa.Float(), nullable=False),
        sa.Column("significant", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_annotation_impacts_id", "annotation_impacts", ["id"], unique=False)
    op.create_index("ix_annotation_impacts_batch_id", "annotation_impacts", ["batch_id"], unique=False)

    op.create_table(
        "sync_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("rows_ingested", sa.Integer(), nullable=False),
        sa.Column("errors", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sync_runs_id", "sync_runs", ["id"], unique=False)

    op.create_table(
        "sync_checkpoints",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("cursor", sa.String(length=128), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sync_checkpoints_id", "sync_checkpoints", ["id"], unique=False)
    op.create_index("ix_sync_checkpoints_source", "sync_checkpoints", ["source"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_sync_checkpoints_source", table_name="sync_checkpoints")
    op.drop_index("ix_sync_checkpoints_id", table_name="sync_checkpoints")
    op.drop_table("sync_checkpoints")

    op.drop_index("ix_sync_runs_id", table_name="sync_runs")
    op.drop_table("sync_runs")

    op.drop_index("ix_annotation_impacts_batch_id", table_name="annotation_impacts")
    op.drop_index("ix_annotation_impacts_id", table_name="annotation_impacts")
    op.drop_table("annotation_impacts")

    op.drop_index("ix_ga4_timeseries_scope_id", table_name="ga4_timeseries")
    op.drop_index("ix_ga4_timeseries_scope_level", table_name="ga4_timeseries")
    op.drop_index("ix_ga4_timeseries_date", table_name="ga4_timeseries")
    op.drop_index("ix_ga4_timeseries_id", table_name="ga4_timeseries")
    op.drop_table("ga4_timeseries")

    op.drop_index("ix_change_events_batch_id", table_name="change_events")
    op.drop_index("ix_change_events_change_type", table_name="change_events")
    op.drop_index("ix_change_events_scope_id", table_name="change_events")
    op.drop_index("ix_change_events_scope_level", table_name="change_events")
    op.drop_index("ix_change_events_timestamp", table_name="change_events")
    op.drop_index("ix_change_events_id", table_name="change_events")
    op.drop_table("change_events")

    op.drop_table("annotation_batches")
