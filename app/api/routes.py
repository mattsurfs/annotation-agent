from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from typing import Optional

from app.connectors.errors import ConnectorConfigError, RetryableConnectorError
from app.core.database import get_db
from app.models import AnnotationBatch, AnnotationImpact, ChangeEvent, GA4Timeseries, SyncCheckpoint, SyncRun
from app.services import run_sync_and_analysis

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/sync/run")
def trigger_sync(source: str = Query(default="mock"), db: Session = Depends(get_db)) -> dict:
    try:
        return run_sync_and_analysis(db=db, source=source)
    except ConnectorConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RetryableConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/annotations")
def list_annotations(limit: int = 20, db: Session = Depends(get_db)) -> list[dict]:
    batches = (
        db.query(AnnotationBatch)
        .order_by(AnnotationBatch.start_date.desc())
        .limit(limit)
        .all()
    )
    payload = []
    for batch in batches:
        impacts = db.query(AnnotationImpact).filter(AnnotationImpact.batch_id == batch.batch_id).all()
        payload.append(
            {
                "batch_id": batch.batch_id,
                "start_date": str(batch.start_date),
                "end_date": str(batch.end_date),
                "grouped_changes": batch.grouped_changes,
                "confidence": batch.confidence,
                "summary": batch.summary,
                "recommendations": batch.recommendations,
                "impacts": [
                    {
                        "metric_name": i.metric_name,
                        "baseline_value": i.baseline_value,
                        "post_value": i.post_value,
                        "delta_pct": i.delta_pct,
                        "p_value": i.p_value,
                        "significant": i.significant,
                    }
                    for i in impacts
                ],
            }
        )
    return payload


@router.get("/timeseries")
def timeseries(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.query(GA4Timeseries).order_by(GA4Timeseries.date.asc()).all()
    return [
        {
            "date": str(r.date),
            "scope_level": r.scope_level,
            "scope_id": r.scope_id,
            "parent_scope_level": r.parent_scope_level,
            "parent_scope_id": r.parent_scope_id,
            "revenue": r.revenue,
            "spend": r.spend,
            "cpc": r.cpc,
            "ctr": r.ctr,
            "cpa": r.cpa,
            "conv_rate": r.conv_rate,
            "roas": r.roas,
        }
        for r in rows
    ]


@router.get("/sync-runs")
def sync_runs(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.query(SyncRun).order_by(SyncRun.started_at.desc()).limit(20).all()
    return [
        {
            "id": r.id,
            "source": r.source,
            "started_at": r.started_at.isoformat(),
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            "status": r.status,
            "rows_ingested": r.rows_ingested,
            "errors": r.errors,
        }
        for r in rows
    ]


@router.get("/sync-checkpoints")
def sync_checkpoints(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.query(SyncCheckpoint).order_by(SyncCheckpoint.source.asc()).all()
    return [
        {
            "source": r.source,
            "cursor": r.cursor,
            "updated_at": r.updated_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/scopes/summary")
def scope_summary(
    scope_level: str = Query(default="account"),
    limit: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[dict]:
    latest_date = db.query(func.max(GA4Timeseries.date)).scalar()
    if not latest_date:
        return []

    rows = (
        db.query(GA4Timeseries)
        .filter(GA4Timeseries.date == latest_date, GA4Timeseries.scope_level == scope_level)
        .order_by(GA4Timeseries.spend.desc())
        .limit(limit)
        .all()
    )

    payload = []
    for row in rows:
        trailing = (
            db.query(GA4Timeseries)
            .filter(
                GA4Timeseries.scope_level == row.scope_level,
                GA4Timeseries.scope_id == row.scope_id,
            )
            .order_by(GA4Timeseries.date.desc())
            .limit(7)
            .all()
        )
        trailing = list(reversed(trailing))
        roas_trend = [r.roas for r in trailing]
        spend_trend = [r.spend for r in trailing]
        payload.append(
            {
                "scope_level": row.scope_level,
                "scope_id": row.scope_id,
                "parent_scope_level": row.parent_scope_level,
                "parent_scope_id": row.parent_scope_id,
                "date": row.date.isoformat(),
                "revenue": row.revenue,
                "spend": row.spend,
                "roas": row.roas,
                "conv_rate": row.conv_rate,
                "cpa": row.cpa,
                "ctr": row.ctr,
                "cpc": row.cpc,
                "roas_trend_7d": roas_trend,
                "spend_trend_7d": spend_trend,
            }
        )
    return payload


@router.get("/changes/recent")
def recent_changes(
    scope_level: Optional[str] = Query(default=None),
    scope_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = db.query(ChangeEvent)
    if scope_level:
        query = query.filter(ChangeEvent.scope_level == scope_level)
    if scope_id:
        query = query.filter(ChangeEvent.scope_id == scope_id)

    rows = query.order_by(ChangeEvent.timestamp.desc()).limit(limit).all()
    return [
        {
            "timestamp": r.timestamp.isoformat(),
            "scope_level": r.scope_level,
            "scope_id": r.scope_id,
            "parent_scope_level": r.parent_scope_level,
            "parent_scope_id": r.parent_scope_id,
            "entity_name": r.entity_name,
            "change_type": r.change_type,
            "batch_id": r.batch_id,
            "payload": r.change_payload,
        }
        for r in rows
    ]
